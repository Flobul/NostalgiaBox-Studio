import http.client
import threading
import ssl
import subprocess
import importlib.util
import secrets


def test_isolated_https_panel(tmp_path, monkeypatch):
    assert importlib.util.find_spec("nbxweb") is not None, "panel must be installed"
    import nbxweb

    key = tmp_path / "key"
    cert = tmp_path / "cert"
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-days",
            "1",
            "-subj",
            "/CN=localhost",
            "-addext",
            "subjectAltName=IP:127.0.0.1",
            "-keyout",
            str(key),
            "-out",
            str(cert),
        ],
        capture_output=True,
        check=True,
    )
    a = secrets.token_urlsafe(32)
    j = secrets.token_urlsafe(32)
    calls = []

    def rpc(r, d):
        calls.append((r, d))
        return 200, {"channel": 2}

    combined = tmp_path / 'combined.pem'
    combined.write_bytes(cert.read_bytes() + key.read_bytes() + cert.read_bytes())
    assert nbxweb.public_certificate(combined) == cert.read_bytes()
    srv = nbxweb.create(
        ("127.0.0.1", 0),
        cert,
        key,
        a,
        j,
        b"<script>void 0</script>",
        rpc,
        ["127.0.0.1/32"],
    )
    run = threading.Thread(target=srv.serve_forever, args=(0.1,), daemon=True)
    run.start()

    def req(path, token=None, method="GET", data=None, **headers):
        conn = http.client.HTTPSConnection(
            "127.0.0.1",
            srv.server_port,
            context=ssl.create_default_context(cafile=str(cert)),
            timeout=3,
        )
        if token:
            headers["Authorization"] = "Bearer " + token
        if data is not None:
            headers["Content-Type"] = "application/json"
        conn.request(method, path, body=data, headers=headers)
        resp = conn.getresponse()
        out = resp.read()
        conn.close()
        assert a.encode() not in out and j.encode() not in out
        return resp.status, out, resp.headers

    try:
        code, html, h = req("/")
        assert (
            code == 200
            and "sha256-" in h["Content-Security-Policy"]
            and "no-store" in h["Cache-Control"]
        )
        assert req("/api/state")[0] == 401
        assert req("/api/state?token=" + a)[0] in (400, 404)
        import json
        import io, base64, zipfile
        from pathlib import Path
        for name in ('snapshots', 'explore'):
            for role, expected in ((None,401),(j,403)):
                assert req('/api/'+name, role, 'POST', '{}')[0] == expected
        path = '/api/network'
        for role, status in ((None, 401), (j, 403)):
            assert req(path, role)[0] == status
            assert req(path, role, 'POST', '{"secondary":null}')[0] == status
        status, raw, _ = req(path, a)
        assert status == 200 and json.loads(raw)['current'] == '127.0.0.1'
        assert req(path, a, 'POST', '{}', Origin='https://untrusted.invalid')[0] == 403
        assert not calls
        import nbx_network
        network_calls = []
        def helper(obj):
            network_calls.append(obj)
            return 200, dict(available=True, profiles=[], pending=None)
        monkeypatch.setattr(nbx_network, 'ipv4_request', helper)
        change = json.dumps({'action': 'apply', 'name': 'eth0'})
        for role, status in ((None, 401), (j, 403)):
            assert req(path, role, 'POST', change)[0] == status
        assert req(path, a, 'POST', change, Origin='https://untrusted.invalid')[0] == 403
        assert not network_calls
        assert req(path, a, 'POST', change)[0] == 200
        assert network_calls == [json.loads(change)]
        path = '/api/jeedom-kit'
        assert req(path)[0] == 401
        assert req(path, j)[0] == 403
        assert req(path+'?file=key', a)[0] == 404
        assert req(path, a, 'POST', '{}')[0] == 404
        code, raw, headers = req(path, a)
        assert code == 200 and 'no-store' in headers['Cache-Control']
        data = json.loads(raw)
        assert set(data) == {'zip'}
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(data['zip'], validate=True))) as z:
            assert sorted(z.namelist()) == ['NostalgiaBox.crt', 'NostalgiaBox.php']
            assert z.read('NostalgiaBox.php') == (Path(nbxweb.__file__).parent / 'integrations/jeedom/NostalgiaBox.php').read_bytes()
            assert z.read('NostalgiaBox.crt') == cert.read_bytes()
        for token, can_edit in ((j, False), (a, True)):
            status, state, _ = req("/api/state", token)
            assert status == 200 and json.loads(state)["studio_access"] is can_edit
        assert req("/api/state", a, Host="untrusted.invalid")[0] in (400, 403)
        assert (
            req("/api/command", a, "POST", "{}", Origin="https://untrusted.invalid")[0]
            == 403
        )
        assert req("/api/settings", j, "POST", "{}")[0] == 403
        assert req("/api/settings", a, "POST", "x" * 18000)[0] == 413
        assert req("/api/command", a, "POST", "{bad")[0] == 400
        assert req("/api/state", a, "POST", "{}")[0] in (404, 405)
        assert req("/api/command", j, "POST", '{"action":"info"}')[0] == 200
        assert req("/api/settings", a, "POST", "{}")[0] == 200
        assert calls == [
            ("state", {}),
            ("state", {}),
            ("command", {"action": "info"}),
            ("settings", {}),
        ]
        assert req('/api/releases', j, 'POST', '{}')[0] == 403
        assert req('/api/releases', a, 'POST', '{}')[0] == 400
        for path in ["information", "studio", "media", "update", "restore", "episode", "rescan", "capture", "tv", "ir", "mix", "features", "maintenance"]:
            verb = "GET" if path in ("information", "studio") else "POST"
            uri = "/api/" + path
            for role, expected in [(j, 403), (None, 401), (a, 200)]:
                assert (
                    req(uri, role, verb, None if verb == "GET" else "{}")[0] == expected
                ), path
            assert calls[-1] == (path, {})
        monkeypatch.delenv('CREDENTIALS_DIRECTORY', raising=False)
        private = tmp_path / 'private'
        private.mkdir(mode=0o700)
        monkeypatch.setenv('STATE_DIRECTORY', str(private))
        value = secrets.token_hex(16)
        payload = json.dumps({'op':'save','key':value})
        url = '/api/tmdb'
        before = len(calls)
        for role, expected in ((None,401),(j,403)):
            assert req(url,role,'POST',payload)[0] == expected
        assert req(url,a,'POST',payload,Origin='https://untrusted.invalid')[0] == 403
        assert req(url,a,'POST','{"op":"save","key":"bad"}')[0] == 400
        assert not list(private.iterdir())
        meta = '/api/metadata'
        for role, expected in ((None,401),(j,403),(a,400)):
            assert req(meta,role,'POST','{}')[0]==expected
        assert req('/api/enrichment',a,'POST','{}')[0]==404
        assert req(meta,a,'POST','{"enabled":true}',Origin='https://untrusted.invalid')[0]==403
        assert req(meta,a,'POST','{"enabled":true}')[0]==200
        assert json.loads(req(meta,a,'POST','{"op":"status"}')[1])['enabled']
        assert req(meta,a,'POST','{"enabled":false}')[0]==200
        code, result, _ = req(url,a,'POST',payload)
        assert code == 200 and json.loads(result) == {'lookup':True,'tmdb_managed':False}
        assert len(calls) == before
        path = private / 'tmdb'
        assert path.stat().st_mode & 0o777 == 0o600 and nbxweb._tmdb_token() == value
        page = req('/api/studio',a)[1]
        assert value.encode() not in page and json.loads(page)['lookup']
        assert req(url,a,'POST','{"op":"clear"}')[0] == 400
        old = tmp_path / 'legacy'
        old.mkdir(); (old/'tmdb').write_text(secrets.token_urlsafe(42))
        monkeypatch.setenv('CREDENTIALS_DIRECTORY',str(old))
        assert req(url,a,'POST',payload)[0] == 409 and nbxweb._tmdb_token() != value
        monkeypatch.delenv('CREDENTIALS_DIRECTORY')
        code, result, _ = req(url,a,'POST','{"op":"clear","confirm":true}')
        assert code == 200 and not json.loads(result)['lookup'] and not path.exists()
        monkeypatch.delenv('STATE_DIRECTORY')
        assert req(url,a,'POST',payload)[0] == 503
        assert req("/api/update", a, "POST", '{"ok":"' + "a" * 17000 + '"}')[0] == 200
        assert req("/api/update", a, "POST", '{"ok":"' + "a" * 170000 + '"}')[0] == 413
        assert req("/api/update", a, "POST", '{"a": NaN}')[0] == 400
        assert req("/api/update", a, "POST", '{"a": 1,"a": 2}')[0] == 400
    finally:
        srv.shutdown()
        srv.server_close()
        run.join(2)




def test_web_waits_only_for_the_configured_address(monkeypatch):
    import errno
    from unittest.mock import Mock, call
    import pytest
    import nbxweb

    address = ('192.0.2.2', 8443)
    missing = OSError(errno.EADDRNOTAVAIL, 'address not ready')
    busy = OSError(errno.EADDRINUSE, 'port busy')
    bind = Mock(side_effect=[missing, missing, object(), busy])
    pause = Mock()
    monkeypatch.setattr(nbxweb, 'Server', bind)
    monkeypatch.setattr(nbxweb.time, 'sleep', pause)
    assert nbxweb.listen(address) is not None
    assert bind.call_args_list == [call(address, nbxweb.Handler)] * 3
    assert pause.call_args_list == [call(1), call(1)]
    with pytest.raises(OSError) as exc:
        nbxweb.listen(address)
    assert exc.value is busy and pause.call_count == 2
    bind.side_effect = missing
    with pytest.raises(OSError) as exc:
        nbxweb.listen(address, retries=1)
    assert exc.value is missing and pause.call_count == 3


def test_tmdb_credentials_only_sent_to_provider(monkeypatch):
    import secrets
    import nbxweb
    from unittest.mock import patch

    monkeypatch.delenv('CREDENTIALS_DIRECTORY', raising=False)
    with patch.object(nbxweb.http.client, 'HTTPSConnection') as https:
        connection = https.return_value
        response = connection.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{}'
        for value in (secrets.token_hex(16), secrets.token_urlsafe(55)):
            monkeypatch.setattr(nbxweb, '_tmdb_token', lambda: value)
            assert nbxweb._tmdb_api('movie/1?language=fr-FR') == {}
            https.assert_called_with('api.themoviedb.org', timeout=3)
            request = connection.request.call_args
            if len(value)==32:
                assert request.args[1] == '/3/movie/1?language=fr-FR&api_key='+value
                assert not request.kwargs.get('headers')
            else:
                assert value not in request.args[1]
                assert request.kwargs['headers']['Authorization'] == 'Bearer '+value


def test_automation_denial_reads_bounded_body_before_tls_close():
    import io
    from types import SimpleNamespace
    from nbxweb import Handler

    h = object.__new__(Handler)
    h.server = SimpleNamespace(
        host="host:8443", admin="Bearer editor", automation="Bearer reader"
    )
    h.path = "/api/settings"
    h.command = "POST"
    h.headers = http.client.HTTPMessage()
    for key, value in {
        "Host": "host:8443",
        "Authorization": "Bearer reader",
        "Content-Length": "2",
        "Content-Type": "application/json",
    }.items():
        h.headers[key] = value
    h.rfile = io.BytesIO(b"{}")
    h.reply = lambda status: (status, h.rfile.tell())
    assert h.do_POST() == (403, 2)
    h.headers.replace_header("Content-Length", "99999999")
    h.rfile.seek(0)
    assert h.do_POST()[1] == 0
