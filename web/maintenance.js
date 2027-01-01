// Included before the main script. Keep all state scoped to this admin session.
'use strict';
window.initMaintenance = function ({api, notice, t, apiError = message => message}) {
  if (!t) t = (msg, params = {}) => msg.replace(/\{(\w+)\}/g, (field, name) => params[name] ?? field);
  const updates = document.getElementById('updatesContent');
  const storage = document.getElementById('storageContent');
  const roots = [updates, storage];
  let refreshPending = false, stopped = false, sending = false, timer, selected, watching, snapshot, previous = '';

  function el(tag, cls, ...children) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    node.append(...children);
    return node;
  }
  const hint = text => el('p', 'hint', text);
  const text = message => el('p', 'subtitle', message);
  const sheet = title => el('section', 'sheet', el('h3', '', title));
  function button(label, fn, cls = '') {
    const node = el('button', cls, label);
    node.type = 'button';
    node.addEventListener('click', fn);
    return node;
  }
  function heading(title) {
    return el('div', 'bar', el('h2', '', title), button(t('Actualiser'), () => refresh(), 'flat'));
  }
  function confirmed(label, question, body, cls = 'primary') {
    return button(label, () => {
      if (!stopped && !sending && window.confirm(question)) return refresh({...body, confirm: true});
    }, cls);
  }
  function disableControls() {
    for (const root of roots) {
      for (const control of root.querySelectorAll('button,select')) control.disabled = true;
    }
  }
  function feedback(message, error = false) {
    const p = el('p', error ? 'notice' : 'subtitle', message);
    p.setAttribute('role', error ? 'alert' : 'status');
    return p;
  }
  function offline() {
    const section = sheet(t('Maintenance indisponible'));
    section.append(text(t('Vérifiez l’agent facultatif nbx-maint sur la box.')), button(t('Réessayer'), () => refresh()));
    return section;
  }

  function preview(section, job, profile) {
    const plan = job.result;
    let question;
    const stable = job.action === 'release_preview';
    if (profile) {
      section.append(text(t('Branche locale : {branch}', {branch: plan.local_branch})), hint(t('Actuelle : {current}', {current: plan.current})),
        hint(t('Proposée : {target}', {target: plan.target})));
      if (stable) {
        section.append(text(t('Release stable : {tag} · {asset}', {tag: plan.tag, asset: plan.asset})),
          hint('SHA-256 · ' + plan.sha256));
        question = t('Installer {tag} depuis {repo} ? Le lecteur redémarrera en veille. En cas d’échec, Studio tentera de restaurer la version précédente.',
          {tag: plan.tag, repo: profile.repo}) + '\n' + plan.target + '\nSHA-256 · ' + plan.sha256;
      } else question = t('Avancer {local} vers {branch} ({target}) dans {path} ?\n{repo}\nLe lecteur devra être redémarré.', {
        local: plan.local_branch, branch: profile.branch, target: plan.target, path: profile.path, repo: profile.repo
      });
    } else {
      const list = el('div', 'list');
      for (const name of plan.packages) list.append(el('div', 'entryLine', name));
      section.append(list);
      if (plan.packages.length !== plan.count) {
        section.append(feedback(t('Aperçu incomplet. Vérifiez les mises à jour localement.'), true));
        return;
      }
      question = plan.count === 1
        ? t('Mettre à jour 1 paquet Linux ? Des services peuvent redémarrer. Ne coupez pas l’alimentation.')
        : t('Mettre à jour {count} paquets Linux ? Des services peuvent redémarrer. Ne coupez pas l’alimentation.', {count: plan.count});
    }
    if (!plan.count) {
      section.append(feedback(profile ? t('Cette version est à jour.') : t('Aucune mise à jour disponible.')));
      return;
    }
    const summary = profile
      ? (plan.count === 1 ? t('1 commit en avance rapide') : t('{count} commits en avance rapide', {count: plan.count}))
      : (plan.count === 1 ? t('1 paquet à mettre à jour') : t('{count} paquets à mettre à jour', {count: plan.count}));
    section.append(el('strong', '', summary));
    if (job.token) {
      const until = new Date(Date.now() + job.expires_in * 1000).toLocaleTimeString(t('fr-FR'));
      section.append(hint(t('Confirmation valable jusqu’à {until}. Toute nouvelle opération manuelle remplace cet aperçu.', {until})));
      if (stable && !snapshot.reader?.standby) {
        section.append(hint(t('Passez le lecteur en veille puis actualisez pour confirmer.')));
        return;
      }
      const label = stable ? t('Installer la release stable') :
        profile ? t('Appliquer cette version') : t('Appliquer les mises à jour Linux');
      section.append(confirmed(label, question, {action: 'apply', token: job.token}));
    } else {
      section.append(hint(t('Cet aperçu a expiré. Vérifiez à nouveau avant de confirmer.')));
    }
  }

  const studioRepo = 'Flobul/NostalgiaBox-Studio', originalRepo = 'landonbtw/NostalgiaBox';
  let source = studioRepo, customRepo = '', lookup, drawLookup, drawCommit;
  function repoName(repo) {
    return repo.trim().replace(/^https:\/\/github\.com\//i, '').replace(/\/$/, '').replace(/\.git$/i, '').toLowerCase();
  }
  function originalWarning(repo) {
    return repoName(repo) === originalRepo.toLowerCase()
      ? [feedback(t('Attention : si vous installez la version originale de NostalgiaBox, vous perdrez l’interface web Studio.'), true)] : [];
  }

  function externalLink(label, href) {
    const link = el('a', '', label);
    link.href = href;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    return link;
  }

  // Public notes are untrusted. Build a small Markdown subset as DOM nodes only.
  function releaseNotes(notes) {
    const root = el('div', 'releaseNotes');
    function inline(node, line) {
      const tokens = /`([^`]+)`|\*\*([^*]+)\*\*|\*([^*]+)\*|\[([^\]]+)\]\((https:\/\/[^\s)]+)\)/gi;
      let start = 0;
      for (const match of line.matchAll(tokens)) {
        const [raw, code, bold, emphasis, label, href] = match;
        node.append(line.slice(start, match.index));
        if (href) node.append(externalLink(label, href));
        else node.append(el(code ? 'code' : bold ? 'strong' : 'em', '', code || bold || emphasis));
        start = match.index + raw.length;
      }
      node.append(line.slice(start));
    }
    let list, kind, block;
    for (const line of notes.replace(/\r\n?/g, '\n').split('\n')) {
      if (/^\s*```/.test(line)) {
        list = null;
        if (block) block = null;
        else { block = el('code'); root.append(el('pre', '', block)); }
        continue;
      }
      if (block) { block.append(line + '\n'); continue; }
      const item = /^\s*([-*+]|\d+\.)\s+(.+)$/.exec(line);
      if (item) {
        const tag = item[1].endsWith('.') ? 'ol' : 'ul';
        if (!list || kind !== tag) { list = el(tag); kind = tag; root.append(list); }
        const li = el('li');
        inline(li, item[2]); list.append(li);
        continue;
      }
      list = null;
      if (!line.trim()) continue;
      const heading = /^#{1,6}\s+(.+)$/.exec(line);
      const node = el(heading ? 'h4' : 'p');
      inline(node, heading ? heading[1] : line);
      root.append(node);
    }
    return root;
  }

  function archiveUpdate(list, installed, items) {
    const parse = tag => /^v?(\d{1,9})\.(\d{1,9})\.(\d{1,9})$/.exec(tag)?.slice(1).map(Number);
    const compare = (a,b) => a[0]-b[0] || a[1]-b[1] || a[2]-b[2];
    const local = parse(installed);
    const latest = items.filter(row => !row.pre && parse(row.tag))
      .sort((a,b) => compare(parse(b.tag),parse(a.tag)))[0];
    if (!local || !latest) { list.append(hint(t('Comparaison avec la version stable impossible.'))); return; }
    const diff = compare(parse(latest.tag), local);
    list.append(text(t('Version stable : {tag}', {tag: latest.tag})));
    if (diff > 0) {
      list.append(externalLink(t('Mettre à jour par archive · {tag} ↗', {tag: latest.tag}),
        `https://github.com/${studioRepo}/releases/tag/${latest.tag}`));
    } else list.append(feedback(diff ? t('La version locale est plus récente.') : t('Cette version est à jour.')));
  }

  function publicReleases(panel, reader) {
    const sources = el('select');
    sources.id = 'publicSource';
    for (const value of [studioRepo, originalRepo, '']) {
      const option = el('option', '', value || t('Dépôt personnalisé'));
      option.value = value;
      sources.append(option);
    }
    sources.value = source;
    const field = el('input');
    field.id = 'publicRepo'; field.value = customRepo; field.maxLength = 170;
    const custom = el('div'), warning = el('div'), list = el('div', 'stack');
    const commit = el('div'), mode = hint('');
    commit.setAttribute('aria-live', 'polite');
    const target = () => source || customRepo.trim();
    const loading = () => hint(t('Consultation de GitHub…'));
    const limited = () => hint(t('Accès refusé ou quota GitHub atteint. Réessayez plus tard.'));

    // Maintenance polling may replace the panel while a public read is pending.
    drawCommit = () => {
      const result = lookup.commits.get(lookup.branch);
      commit.replaceChildren(!result ? loading() : result.date
        ? text(t('Dernier commit : {date}', {date: result.date}))
        : result.state === 'limited' ? limited() : hint(t('Date du dernier commit indisponible.')));
    };
    async function selectBranch(branch) {
      const current = lookup;
      current.branch = branch;
      drawCommit();
      if (current.commits.has(branch)) return;
      current.commits.set(branch, null);
      try {
        current.commits.set(branch, await api('releases', {repo: current.repo, branch}));
      } catch { current.commits.set(branch, {state: 'unavailable'}); }
      if (!stopped && lookup === current && current.branch === branch) drawCommit();
    }
    const manual = () => reader?.installation === 'copy' && source === studioRepo;
    const go = button('', async () => {
      const repo = target();
      if (!/^(?:https:\/\/github\.com\/)?[a-zA-Z0-9][a-zA-Z0-9-]{0,38}\/[\w.-]{1,104}\/?$/.test(repo)) {
        list.replaceChildren(hint(t('Saisissez un dépôt GitHub : propriétaire/projet.'))); return;
      }
      const current = lookup = {repo, state: 'loading', commits: new Map()};
      drawLookup();
      try {
        const result = await api('releases', {repo});
        if (stopped || lookup !== current) return;
        current.state = result.state;
        current.items = result.items;
        current.branches = result.branches || [];
        current.branch = ['main', 'master'].find(name => current.branches.includes(name)) || current.branches[0];
      } catch { current.state = 'unavailable'; }
      if (stopped || lookup !== current) return;
      drawLookup();
      if (current.state === 'ready' && current.branch) await selectBranch(current.branch);
    });
    drawLookup = () => {
      go.textContent = manual() ? t('Rechercher une mise à jour') : t('Consulter les branches et releases GitHub');
      go.className = manual() ? 'primary' : '';
      mode.textContent = manual()
        ? t('Studio compare les versions stables du dépôt. Installation manuelle sur la box, sans modification automatique.')
        : t('Consultation uniquement. Les releases concernent tout le dépôt. Aucune installation ni vérification de la version locale.');
      warning.replaceChildren(...originalWarning(target()));
      go.disabled = lookup?.state === 'loading' || !!snapshot?.state?.busy;
      list.replaceChildren();
      if (!lookup) return;
      if (lookup.state === 'loading') { list.append(loading()); return; }
      if (lookup.state === 'limited') { list.append(limited()); return; }
      if (lookup.state !== 'ready') {
        list.append(hint(lookup.state === 'missing' ? t('Dépôt privé ou introuvable (GitHub 404).')
          : t('Consultation indisponible. Réessayez plus tard.'))); return;
      }
      if (manual()) archiveUpdate(list, reader.version, lookup.items);
      if (lookup.branch) {
        const branches = el('select');
        branches.id = 'publicBranch';
        for (const name of lookup.branches) {
          const option = el('option', '', name);
          option.value = name;
          branches.append(option);
        }
        branches.value = lookup.branch;
        branches.disabled = !!snapshot?.state?.busy;
        branches.addEventListener('change', () => selectBranch(branches.value));
        list.append(el('label', 'field', t('Branche GitHub'), branches), commit);
        if (lookup.branches.length === 100) list.append(hint(t('Liste limitée à 100 branches.')));
        drawCommit();
      } else list.append(hint(t('Aucune branche publiée sur ce dépôt.')));
      if (!lookup.items.length) list.append(text(t('Aucune release publiée sur ce dépôt.')));
      for (const row of lookup.items) {
        const summary = [row.tag, row.date, row.pre ? t('Préversion') : t('Stable')].filter(Boolean).join(' · ');
        list.append(el('details', '', el('summary', '', summary), releaseNotes(row.notes || t('Notes indisponibles.'))));
      }
    };
    function showSource() {
      custom.replaceChildren(...(source ? [] : [el('label', 'field', t('Propriétaire/projet'), field)]));
      drawLookup();
    }
    sources.addEventListener('change', () => { source = sources.value; lookup = null; showSource(); });
    field.addEventListener('input', () => { customRepo = field.value; lookup = null; drawLookup(); });
    field.addEventListener('keydown', e => { if (e.key === 'Enter') go.click(); });
    panel.append(el('label', 'field', t('Dépôt GitHub public'), sources), custom, warning, go, mode, list);
    showSource();
  }

  function gitPanel(reader, profiles, job) {
    const panel = sheet(reader?.version ? t('Lecteur · {version}', {version: reader.version}) : t('Lecteur'));
    const copy = reader?.installation === 'copy';
    if (copy) {
      panel.append(text(t('Installation par copie. Aucun dépôt Git actif sur cet exemplaire.')),
        hint(t('Pour le mettre à niveau, déployez une nouvelle archive sur la box.')));
    } else if (reader?.installation === 'git') {
      panel.append(text(t('Clone Git détecté.')));
    } else {
      panel.append(text(reader ? t('Mode d’installation inconnu.') : t('Lecteur indisponible.')));
    }
    publicReleases(panel, reader);
    if (!profiles?.length) {
      if (profiles && !copy) panel.append(hint(t('Aucun profil Git autorisé dans Studio.')));
      return panel;
    }
    // Display order only: never add public repositories to the approved set.
    const priority = p => repoName(p.repo) === studioRepo.toLowerCase() ? 0 : 1;
    profiles = [...profiles].sort((a,b) => priority(a) - priority(b));
    const chosen = profiles.find(p => p.id === selected) || profiles[0];
    selected = chosen.id;
    panel.append(hint(copy ? t('Ces profils Git concernent les clones approuvés, pas cette copie.') :
      t('Seules les combinaisons approuvées sur la box sont proposées.')));
    const fields = el('div', 'fields');
    let choices = profiles;
    for (const [field, label] of [['path',t('Dossier du clone')], ['repo',t('Dépôt HTTPS')], ['branch',t('Branche source')]]) {
      const allowed = choices;
      const select = el('select');
      select.id = 'nbxGit_' + field;
      for (const value of new Set(allowed.map(p => p[field]))) {
        const option = el('option', '', value);
        option.value = value;
        select.append(option);
      }
      select.value = chosen[field];
      select.addEventListener('change', () => {
        if (stopped) return;
        selected = allowed.find(p => p[field] === select.value).id;
        render();
        document.getElementById(select.id).focus();
      });
      fields.append(el('label', 'field', label, select));
      choices = choices.filter(p => p[field] === chosen[field]);
    }
    panel.append(fields, ...originalWarning(chosen.repo), hint(t('La vérification récupère les révisions sans modifier les fichiers du lecteur.')),
      button(t('Mettre à jour') + ' · ' + t('Vérifier la version'),
        () => refresh({action: 'git_preview', id: chosen.id}), 'primary'));
    const stable = reader?.installation === 'git' && snapshot.state?.releases?.includes(chosen.id);
    if (stable) panel.append(button(t('Vérifier la release stable'),
      () => refresh({action: 'release_preview', id: chosen.id})));
    if ((job?.action === 'git_preview' || (stable && job?.action === 'release_preview')) &&
        job.state === 'done' && job.profile === chosen.id) {
      preview(panel, job, chosen);
    }
    return panel;
  }

  function aptInfo(panel, local, details) {
    if (!local) return; // Compatible with earlier versions of the web service.
    if (local.state === 'loading') {
      panel.append(hint(t('Lecture des index locaux…')));
      return;
    }
    if (!['ready', 'no_index'].includes(local.state) || !Array.isArray(local.packages)) {
      panel.append(hint(t('Versions APT indisponibles sur cette machine.')));
      return;
    }
    for (const pkg of local.packages) {
      const current = pkg.installed ? t('installée : {version}', {version: pkg.installed}) : t('non installé');
      details.append(text(t('{name} · {current} · proposée : {candidate}', {
        name: pkg.name, current, candidate: pkg.candidate || t('inconnue')
      })));
    }
    if (local.state === 'no_index') {
      panel.append(hint(t('Index locaux indisponibles. Impossible de déterminer les mises à jour.')));
      return;
    }
    details.append(hint(Number.isFinite(local.index_mtime)
      ? t('Index locaux · date indicative du plus récent : {date}. Lecture seule, sans actualisation des dépôts.', {
          date: new Date(local.index_mtime * 1000).toLocaleString(t('fr-FR'))
        })
      : t('Index locaux. Lecture seule, sans actualisation des dépôts.')));
    if (local.count === 0) {
      panel.append(text(t('Aucune mise à jour connue dans ces index.')));
    } else if (local.count > 0 && Array.isArray(local.updates)) {
      const title = local.count === 1 ? t('1 mise à jour connue') : t('{count} mises à jour connues', {count: local.count});
      const list = el('div', 'list');
      for (const pkg of local.updates) {
        list.append(el('div', 'entryLine', `${pkg.name} · ${pkg.installed} → ${pkg.candidate}`));
      }
      const summary = local.truncated ? t('{title} · liste partielle ({shown} sur {count})', {
        title, shown: local.updates.length, count: local.count
      }) : title;
      panel.append(text(title));
      details.append(el('details', '', el('summary', '', summary), list));
    }
  }

  function aptPanel(active, job, local, system) {
    const panel = sheet(t('Système d’exploitation'));
    const details=el('details','',el('summary','',t('Détails techniques')));
    if(system){
      panel.append(text(system.name));
      const labels={standard:t('Support standard'),lts:t('Support prolongé (LTS)'),soon:t('Fin de support proche'),ended:t('Support terminé')};
      details.append(hint([system.arch,system.manager,labels[system.support]||t('Support inconnu'),system.end].filter(Boolean).join(' · ')),
        hint(t('Diagnostic local du {date}',{date:system.checked})));
      if(system.manager!=='APT'){
        panel.append(text(t('Recherche de mises à jour indisponible pour ce système.')),details);return panel;
      }
    }
    aptInfo(panel, local, details);
    if (active !== true) {
      details.append(text(t('APT : actualisation des index, simulation et installation verrouillées dans Studio.')),
        hint(t('Sur la box, l’administrateur définit "apt": true dans /etc/nbx-maint/policy.json puis redémarre nbx-maint après les tâches en cours.')));
      panel.append(hint(t('Consultation uniquement.')),details);
      return panel;
    }
    panel.append(button(t('Rechercher les mises à jour'), () => refresh({action: 'apt_preview'})),details);
    if (job?.action === 'apt_preview' && job.state === 'done') preview(panel, job);
    return panel;
  }

  // Keep only the reader's observations, never sources, options or live playback data.
  function readerInfo(info) {
    if (!info) return null;
    const media_mounts = Array.isArray(info.media_mounts) ? info.media_mounts
      .filter(m => typeof m?.target === 'string' && /^\/(?!\/)/.test(m.target) &&
        typeof m.fs === 'string' && /^[\w.+-]+$/.test(m.fs) && typeof m.read_only === 'boolean')
      .map(({target, fs, read_only}) => ({target, fs, read_only})) : null;
    const installation = ['copy', 'git'].includes(info.installation) ? info.installation : 'unknown';
    const version = typeof info.version === 'string' ? info.version : '';
    return {media_mounts, installation, version, system:info.system, standby:info.standby === true};
  }

  function mountLabel({fs, read_only}) {
    const kind = /^(cifs|smb3?)$/i.test(fs) ? `SMB (${fs})` : /^nfs4?$/i.test(fs) ? `NFS (${fs})` : fs;
    return `${kind} · ${read_only ? t('lecture seule') : t('lecture et écriture (rw)')}`;
  }

  function inventory(reader, remaining) {
    const panel = sheet(t('Montages détectés par le lecteur'));
    const items = reader?.media_mounts;
    if (!items) panel.append(text(reader ? t('Inventaire indisponible.') : t('Lecteur indisponible.')));
    else if (!items.length) panel.append(text(t('Aucun montage détecté dans le dossier des médias.')));
    else if (!remaining.size) panel.append(hint(t('Voir les profils gérés ci-dessous.')));
    else {
      const list = el('div', 'list');
      for (const item of remaining.values()) {
        list.append(el('div', 'entryLine', el('strong', 'entryName', item.target), hint(mountLabel(item))));
      }
      panel.append(list, hint(t('Sans profil autorisé correspondant dans nbx-maint, ces montages restent en consultation seule.')));
    }
    return panel;
  }

  let kind, editing;
  const modes = item => ({manual: t('Connexion manuelle'), demand: t('À la demande'), startup: t('Au démarrage'),
    ...(item.type === 'usb' ? {insert: t('Au branchement USB, en veille')} : {})});

  function preferences(panel, item) {
    const name = el('input');
    name.type = 'text';
    name.maxLength = 48;
    name.value = item.label;
    const mode = el('select');
    const labels = modes(item);
    for (const [value, label] of Object.entries(labels)) {
      const option = el('option', '', label);
      option.value = value;
      mode.append(option);
    }
    mode.value = item.mode || 'manual';
    mode.disabled = item.fstab && item.system_mode === 'demand';
    const save = button(item.managed ? t('Enregistrer la source') : t('Ajouter cette source'), () => {
      const label = name.value.trim();
      if (!label || /[\\/]/.test(label)) return notice(t('Choisissez un nom sans barre oblique.'), true);
      if (sending || stopped || !window.confirm(t('Enregistrer « {label} » pour {target} · {mode} ?',
          {label, target: item.target, mode: labels[mode.value]}))) return;
      editing = null;
      return refresh({action: item.managed ? 'source_edit' : 'source_add', id:item.id, confirm:true, label, mode:mode.value});
    }, 'primary');
    panel.append(el('label', '', t('Nom de la source'), name), el('label', '', t('Mode de connexion'), mode),
      hint(mode.disabled ? t('Le système conserve son montage à la demande.') :
        t('À la demande : lancez une analyse en veille. Au démarrage : première veille après le lancement du service.')), save);
  }

  function sourceCard(item, observed) {
    const {id, label, target, type, managed, mounted, fstab} = item;
    const panel = sheet(`${label} · ${type.toUpperCase()}`);
    const actions = el('div', 'buttons');
    const status = item.conflict ? t('Point occupé ou non conforme') : item.stale ? t('Montage USB déconnecté') :
      mounted ? t('Monté') : item.available === false ? t('Support absent') : t('Non monté');
    panel.append(el('strong', '', status), hint(target));
    if (type === 'usb') panel.append(hint(`${item.fs} · UUID ${item.uuid}`));
    if (label !== id) panel.append(hint(id));
    if (managed) panel.append(text(modes(item)[item.mode]));
    if (observed) panel.append(hint(t('Vu par le lecteur : {mount}', {mount: mountLabel(observed)})));
    else if (mounted) panel.append(feedback(t('Montage non vérifié en lecture seule dans le lecteur.'), true));
    if (item.issue) panel.append(feedback(sourceError(item.issue), true));
    if (fstab && mounted) panel.append(hint(item.host_ro ? t('Hôte : lecture seule') : t('Hôte : lecture et écriture (rw)')));
    if (fstab && !item.switchable && !item.conflict) {
      panel.append(hint(t('Montage système protégé : ro,nosuid,nodev,noexec sont requis dans fstab et sur le volume actif.')));
    }
    if (item.conflict) {
      panel.append(hint(t('Demandez une vérification locale. Aucun montage étranger ne sera démonté.')));
      return panel;
    }
    const readable = mounted && observed?.read_only;
    const canMount = !mounted && !observed && item.available !== false && !!snapshot.reader?.media_mounts;
    if ((managed || item.direct) && (!fstab || item.switchable)) {
      if (canMount || readable) {
        const attach = !managed && !fstab && type === 'usb';
        let question = mounted ? t('Démonter {target} ? Arrêtez la lecture au préalable.', {target}) :
          attach ? t('Monter {target} en lecture seule, vérifier l’accès puis enregistrer cette source USB en connexion manuelle ?', {target}) :
          t('Monter {description} en lecture seule dans {target} ?', {description:label, target});
        if (fstab && item.system_mode === 'demand') {
          question += '\n' + (mounted ? t('Le montage à la demande sera également arrêté.') :
            t('Le montage à la demande sera également activé.'));
        }
        actions.append(confirmed(mounted ? t('Démonter') : t('Monter'), question,
          {action:mounted ? 'source_unmount' : attach ? 'source_attach' : 'source_mount', id}, mounted ? 'danger' : 'primary'));
      } else if (observed) {
        panel.append(hint(t('État incohérent entre le lecteur et l’hôte. Actualisez et vérifiez le montage localement.')));
      }
    }
    if (fstab && !managed) {
      if (readable) actions.append(confirmed(t('Confier ce montage à Studio'),
        t('Confier {target} à Studio ? Le lecteur vérifiera l’accès. Aucun changement de fstab ni du montage actuel.', {target}),
        {action:'source_adopt', id}));
      else if (!item.direct) panel.append(hint(t('Le montage système doit être visible en lecture seule dans le lecteur.')));
    } else {
      if ((managed && readable) || (canMount && !fstab)) actions.append(confirmed(t('Tester la lecture'), mounted ?
        t('Vérifier la lecture dans {target} ?', {target}) :
        t('Monter temporairement {target} en lecture seule, tester puis démonter ?', {target}), {action:'source_test', id}, ''));
      if (managed) {
        actions.append(button(t('Modifier la source'), () => { editing = editing === id ? null : id; render(); }));
        if (fstab || !mounted) actions.append(confirmed(t('Retirer la source'),
          t('Retirer {label} de Studio ? Aucun fichier ne sera effacé. La configuration système reste en place.', {label}),
          {action:'source_remove', id}, 'danger'));
        else panel.append(hint(t('Démontez avant de retirer la configuration.')));
      }
    }
    panel.append(actions);
    if ((managed && editing === id) || (!managed && !fstab && item.tested && canMount)) preferences(panel, item);
    return panel;
  }

  function wizard(items) {
    const panel = sheet(t('Ajouter une source'));
    panel.append(hint(t('Choisissez un profil autorisé sur la box. Testez la lecture, puis validez sous cinq minutes.')));
    const choices = el('div', 'buttons');
    for (const type of ['smb','nfs','usb']) {
      const choose = button(type.toUpperCase(), () => { kind = type; render(); });
      choose.setAttribute('aria-pressed', String(kind === type));
      choices.append(choose);
    }
    panel.append(choices);
    if (kind) {
      const matches = items.filter(item => item.type === kind);
      if (!matches.length) panel.append(hint(t('Aucun profil disponible pour ce type. L’administrateur doit l’autoriser sur la box.')));
      else panel.append(el('div', 'stats', ...matches.map(item => sourceCard(item))));
    }
    return panel;
  }

  function sourceError(message) {
    switch (message) {
      case 'Lecteur occupé ou indisponible : passez en veille et attendez la fin de l’analyse.':
        return t('Lecteur occupé ou indisponible : passez en veille et attendez la fin de l’analyse.');
      case 'Montage non vérifié en lecture seule dans le lecteur.':
        return t('Montage non vérifié en lecture seule dans le lecteur.');
      case 'Testez la lecture avant de valider la source.':
        return t('Testez la lecture avant de valider la source.');
      case 'Vérifiez la source, son autorisation et son état de montage.':
        return t('Vérifiez la source, son autorisation et son état de montage.');
      case 'Montage système non conforme : vérifiez la configuration locale.':
        return t('Montage système non conforme : vérifiez la configuration locale.');
      default: return apiError(message);
    }
  }

  function mountPanel(item, observed) {
    const usb = item.type === 'usb';
    const panel = sheet(item.id + ' · ' + item.type.toUpperCase());
    const description = usb ? `${item.fs} · UUID ${item.uuid}` : item.source;
    const state = item.conflict ? t('Point occupé ou non conforme') : item.stale ? t('Montage USB déconnecté') :
      item.mounted ? (observed ? t('Monté') : t('Monté en lecture seule')) : usb && !item.available ? t('Support absent') : t('Non monté');
    panel.append(el('strong', '', state), text(description), hint(item.target));
    if (observed) panel.append(hint(t('Vu par le lecteur : {mount}', {mount: mountLabel(observed)})));
    if (item.issue) panel.append(feedback(apiError(item.issue), true));
    const actions = el('div', 'buttons');
    if (item.conflict) {
      panel.append(hint(t('Demandez une vérification locale. Aucun montage étranger ne sera démonté.')));
    } else if (item.mounted) {
      if (item.reconnect) panel.append(hint(t('Désactivez la reconnexion avant de démonter.')));
      else actions.append(confirmed(t('Démonter'), t('Démonter {target} ? Arrêtez la lecture au préalable.', {target: item.target}),
        {action: 'unmount', id: item.id}, 'danger'));
    } else if (!usb || item.available) {
      actions.append(confirmed(t('Monter'), t('Monter {description} en lecture seule dans {target} ?', {description, target: item.target}),
        {action: 'mount', id: item.id}));
    }
    if (!item.conflict && (!snapshot.reader || (item.mounted ? !observed?.read_only : observed))) {
      for (const control of actions.querySelectorAll('button')) control.disabled = true;
      if (snapshot.reader?.media_mounts) {
        panel.append(hint(t('État incohérent entre le lecteur et l’hôte. Actualisez et vérifiez le montage localement.')));
      }
    }
    if (usb && typeof item.reconnect === 'boolean') {
      const label = item.reconnect ? t('Désactiver la reconnexion') : t('Activer la reconnexion');
      panel.append(hint(item.reconnect
        ? t('Reconnexion USB : activée. Ce réglage est conservé au redémarrage.')
        : t('Reconnexion USB : désactivée. Ce réglage est conservé au redémarrage.')));
      actions.append(confirmed(label, t('{label} pour {id} ? Le montage automatique est vérifié toutes les 15 secondes.', {label, id: item.id}),
        {action: 'reconnect', id: item.id, enabled: !item.reconnect}, ''));
    }
    panel.append(actions);
    return panel;
  }

  // Translate only the agent’s known success messages. Keep diagnostics verbatim.
  function jobMessage(job) {
    if (job.action?.startsWith('release_')) {
      switch (job.error) {
        case 'Release stable ou bundle SHA-256 non vérifiable.':
          return t('Release stable ou bundle SHA-256 non vérifiable.');
        case 'Activation impossible. Version précédente restaurée.':
          return t('Activation impossible. Version précédente restaurée.');
        case 'Restauration non vérifiée. Contrôlez le lecteur localement.':
          return t('Restauration non vérifiée. Contrôlez le lecteur localement.');
      }
    }
    if (job.error) return job.action?.startsWith('source_') ? sourceError(job.error) : apiError(job.error);
    const message = job.result?.message;
    switch (message) {
      case 'Release activée et vérifiée en veille.':
        return t('Release activée et vérifiée en veille.');
      case 'Lecture vérifiée.':
        return t('Lecture vérifiée.');
      case 'Source mise à jour.':
        return t('Source mise à jour.');
      case 'Reconnexion USB activée.':
        return t('Reconnexion USB activée.');
      case 'Reconnexion USB désactivée.':
        return t('Reconnexion USB désactivée.');
      case 'Montage vérifié.':
        return t('Montage vérifié.');
      case 'Démontage vérifié.':
        return t('Démontage vérifié.');
      case 'Clone mis à jour. Redémarrez le lecteur pour l’activer.':
        return t('Clone mis à jour. Redémarrez le lecteur pour l’activer.');
      case 'Mise à jour APT terminée. Vérifiez si un redémarrage est nécessaire.':
        return t('Mise à jour APT terminée. Vérifiez si un redémarrage est nécessaire.');
      default:
        return message;
    }
  }

  function render() {
    const {state, reader} = snapshot;
    const remaining = new Map(reader?.media_mounts?.map(item => [item.target, item]));
    if (!state) {
      updates.replaceChildren(gitPanel(reader), ...(reader?.system?[aptPanel(false,null,null,reader.system)]:[]), offline());
      storage.replaceChildren(inventory(reader, remaining), offline());
      return;
    }
    const {git, apt, mounts, busy, job} = state;
    const up = el('div', 'stack', heading(t('Mises à jour')));
    const sources = mounts.filter(item => item.wizard);
    const profiles = mounts.filter(item => !item.wizard).map(item => {
      const observed = remaining.get(item.target);
      if (item.mounted && observed) remaining.delete(item.target);
      return mountPanel(item, observed);
    });
    const visible = item => item.managed || item.fstab || item.direct;
    const cards = sources.filter(visible).map(item => {
      const observed = remaining.get(item.target);
      if (observed) remaining.delete(item.target);
      return sourceCard(item, observed);
    });
    const media = el('div', 'stack', heading(t('Partages et supports')), inventory(reader, remaining));
    if (busy) {
      const labels = {
        git_preview: t('Vérification Git en cours…'),
        release_preview: t('Vérification de la release et du SHA-256…'),
        release_apply: t('Installation et contrôle du lecteur en veille…'),
        apt_preview: t('Simulation APT en cours…'),
        git_apply: t('Mise à jour du lecteur en cours…'),
        apt_apply: t('Installation des paquets en cours…'),
        source_mount: t('Montage en cours…'),
        source_attach: t('Montage en cours…'),
        source_unmount: t('Démontage en cours…'),
        mount: t('Montage en cours…'),
        unmount: t('Démontage en cours…'),
        reconnect: t('Réglage USB en cours…')
      };
      const activity = job?.state === 'running' ? labels[job.action] || t('Opération de stockage en cours…') :
        sources.length ? t('Opération de stockage en cours…') : t('Reconnexion USB en cours…');
      for (const panel of [up, media]) panel.append(feedback(activity));
    } else if (job) {
      const panel = job.action?.startsWith('source_') || ['mount','unmount','reconnect'].includes(job.action) ? media : up;
      const message = jobMessage(job);
      if (message) panel.append(feedback((job.profile ? job.profile + ' · ' : '') + message, !!job.error));
    }
    up.append(el('div', 'split', gitPanel(reader, git, job), aptPanel(apt, job, state.apt_local, reader?.system)));
    if (mounts.length) media.append(hint(t('Passez le lecteur en veille. Les analyses et la lecture sont suspendues pendant chaque opération.')));
    if (sources.length) {
      media.append(...cards);
      const available = sources.filter(item => !visible(item));
      if (available.length) media.append(wizard(available));
    } else if (profiles.length) {
      media.append(el('h3', '', t('Profils gérés')), hint(t('Seuls ces profils permettent de monter ou démonter un support dans Studio.')),
        el('div', 'stats', ...profiles));
    } else {
      media.append(text(t('Aucun profil géré. Studio ne peut ni monter ni démonter de support.')));
    }
    updates.replaceChildren(up);
    storage.replaceChildren(media);
    if (busy) disableControls();
  }

  async function refresh(command) {
    if (stopped || sending) return;
    let reader = null;
    sending = true;
    clearTimeout(timer);
    if (command) {
      disableControls();
      previous = '';
    }
    try {
      if (command) {
        try {
          const response = await api('maintenance', command);
          if (stopped) return;
          watching = response.job.id;
        } catch (error) {
          if (stopped || error.obsolete) return;
          notice(error.message, true); // no automatic retry of a mutation
        }
      }
      const [agent, player] = await Promise.allSettled([api('maintenance', {action: 'status'}), api('information')]);
      if (stopped || agent.reason?.obsolete || player.reason?.obsolete) return;
      const state = Array.isArray(agent.value?.git) && Array.isArray(agent.value?.mounts) ? agent.value : null;
      reader = readerInfo(player.value);
      snapshot = {state, reader};
      const key = JSON.stringify(snapshot, (name, value) => name === 'expires_in' ? undefined : value);
      if (key !== previous) render();
      previous = key;
      if (!state) return;
      const job = state.job;
      if (watching && !state.busy) {
        if (job?.id !== watching) notice(t('Résultat remplacé ou service redémarré. Vérifiez l’état avant de recommencer.'), true);
        else notice(jobMessage(job) || t('Vérification terminée.'), !!job.error);
        watching = null;
      }
      const pending = state.busy || state.apt_local?.state === 'loading';
      if (pending || state.mounts.length || job?.token) {
        timer = setTimeout(() => refresh(), pending ? 1200 : 15000);
      }
    } catch (error) {
      if (!stopped && !error.obsolete) {
        previous = '';
        snapshot = {state: null, reader};
        render();
      }
    } finally {
      sending = false;
      if(refreshPending && !stopped){refreshPending=false;refresh()}
    }
  }

  for (const root of roots) root.replaceChildren(feedback(t('Lecture des informations…')));
  refresh();
  function cleanup() {
    stopped = true;
    clearTimeout(timer);
    snapshot = null;
    previous = '';
    for (const root of roots) root.replaceChildren();
  }
  cleanup.refresh = () => {
    if (!sending) return refresh();
    // Coalesce a tab switch during a pending read, never repeat a command.
    refreshPending = true;
  };
  cleanup.localize = () => { if (!stopped && snapshot) render(); };
  return cleanup;
};
