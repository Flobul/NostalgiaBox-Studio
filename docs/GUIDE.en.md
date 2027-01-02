# NostalgiaBox Studio · User guide

[Français](GUIDE.md) · **English** · [Deutsch](GUIDE.de.md) · [Italiano](GUIDE.it.md) · [Español](GUIDE.es.md) · [Português](GUIDE.pt.md) · [Nederlands](GUIDE.nl.md)

> Machine translation. Check the French original before running administrative commands. Screenshots show the French interface.

With Studio, a channel can play an entire folder, a selection of episodes or a mix of several collections. You can choose a show with the remote control, prepare the week from your phone and control the image without being in front of the TV.

[Install Studio](INSTALLATION.en.md) · [Migration and backups](MIGRATION.en.md) · [Configure storage and updates](MAINTENANCE.en.md) · [Voice control and external control](INTEGRATIONS.en.md)

The images in this guide have been produced with the HTTPS panel and the TV menu rendering engine, on demonstration media. IR reception and storage media are simulated. Channel titles and sample profiles are not imposed on your installation.

## 01 · Your first channel

**To start**, after installation, place a video in `/srv/nostalgiabox/media/Videos/`. The name `Videos` starts with a capital and does not take on any accent. The initial channel is **2**. It works even if you do not have NAS or IR receiver.

1. Open the HTTPS address of the player. By default: `https://127.0.0.1:8443/` on the machine or tunnel described in the installation. From the phone, use the authorized IP box and check the certificate.
2. In the **Interface language** banner, choose **Français**, **English**, **Deutsch**, **Español**, **Italiano**, **Nederlands** or **Português** (Portugal). The first time, Studio uses the browser language, including its regional variants, or English if it is not offered. Your choice is stored on this browser if local storage is allowed. Translations are integrated with Studio, including maintenance ones. This choice does not change the menus on the TV, audio tracks, or subtitles. Enter key **admin** in **Access key**, then choose **Sign in**. The key remains in this tab: a full update of the page or a disconnection of the page.
3. In **Library → Scan**, choose **Refresh folders** and wait until the end of the search. Check the file in **Programming → Channels → All videos**, then choose **Save draft**. If your media are elsewhere, replace the folder of this first channel rather than keep an empty channel.
4. In **Live**, choose channel 2. Check the sound, then **Capture frame**. A first JPEG confirms that the player decodes the video, not that cable HDMI or speakers work.

**Live** opens from the moment of connection. With Administration access, choose a category in the banner: **Live**, **Programming**, **Library**, **Player** or **System**. The first page of the category opens and its other pages appear just below. The key control only gives access to the remote control.

**To find a setting**, type for example `luminosite` in the search bar to the right of the categories. It allows you to find a page or setting from any heading. Select the result to access the cursor directly; Enter chooses the first result and Escape closes the list. In **Library → Catalog**, a separate search is made for videos, even those that are not assigned to any channel.

| Heading | Pages |
| --- | --- |
| Live | Switch channels |
| Programming | Channels, Schedules, TV Grid, Broadcasting |
| Library | Catalogue, History, Analysis, Storage |
| Player | Reading, Sound and Subtitles, Image, TV Display, Remote Control, Watch |
| System | Access, Integrations, Updates, Information, Backup |

**Where to record?** Channels, schedules and settings share a draft. The list of modified pages remains visible while browsing. **Save draft** applies the set, **Reload draft** abandons changes on all these pages after confirmation. TV options have their own buttons, keys are saved one by one and zapping commands are immediate. No maintenance operation starts when recording the draft.

The language selector stays in the header before you sign in and on every tab. To change the access key, sign out.

### TV menu language

The TV menu language is independent of the web interface. On the player, run `sudo systemctl edit nostalgiabox.service` and add these lines in the editable area:

```ini
[Service]
Environment=NBX_UI_LOCALE=de
```

Replace `de` with the desired code: `fr`, `en`, `de`, `es`, `it`, `nl` or `pt`. French is used by default. Save then, after playback, run `sudo systemctl restart nostalgiabox.service`. This command interrupts playback. Your channel names and files are not translated.

**Mobile**, open the selector to the left of the search to change the category. Finish with **Sign out** on a shared device.

![TV options on a phone screen](images/mobile.png)

### Linking a browser without entering a key

**No remote.** Leave the TV on with the player’s input selected. The player can be playing or on standby. Close the TV menus. On the HTTPS sign-in page, choose **Administration** (all settings) or **Remote control** (controls only), then **Show code on TV**. The six digits appear only on the TV for **5 seconds**. On the same device, enter the code and a browser name, then click **Pair**. You have **2 minutes** and up to five attempts. A new request replaces the previous code. The TV can show up to three codes per minute. Never share this code. If you did not request it, enter nothing.

**Alternative without an OK button**: Leave the TV on and put the **player** on standby. Hold **Mute** three seconds, then release. Choose the role with **P+ / P−** and start again the long support to display the code. If you have selected **Info** as a shortcut, use this key instead of Muet. If the shortcut is disabled, use OK.

When playing, close the TV menus and wait until the channel is entered. On the physical remote control, press **OK**. Choose **Remote control** or **Administration** with the arrows or **P+ / P−**. On the same remote control, confirm with **OK** or hold the indicated key three seconds and then release. A brief press on the latter cancels the choice. In Studio, in HTTPS, give a name to the browser (e.g. "tablet of the living room") and enter the six-digit code displayed on the TV. This name is only used to recognize and revoke an access, not to be logged in. Choose **Pair**. The code can be used only once for two minutes. Only the physical remote control opens the revocation menu on the TV.

The browser retains its access for up to 90 days. On a shared device, close the session after use. To remove an access, open **System → Access → Paired browsers**. In case of loss of access, you can revoke all browsers from the same physical menu, then associate a new one. Existing keys and administration SSH are independent of this association.

## 02 · Change channels and take screenshots

Click on a channel or use **P − / P +**. The **Back** button in between reminds the last channel. **TV info** displays the information on the TV, unlike the **System → Information** tab that presents them in the browser. Set the volume with the cursor or use **Mute**. **Standby** and the alarm is about the player, not the whole machine.

**TV navigation** controls the menus displayed on the TV. First activate their options. The arrows move the selection, **OK** valid, **Back** in this pad closes the menu or returns to the previous level.

**TV picture** is available in two locations: **Live** and **System → Updates**. Click on **Capture frame**, then **Download JPEG**. The legend specifies the time and mode: the player window if the output allows it, if not video alone, without the menus. The photograph is kept in 1,280 × 720 pixels. It is kept in the browser session, not archived on the player. The downloaded file remains on your device.

It is not a live broadcast or a copy of the Linux desk. On standby or without a program, capture is refused. Wait about a second between two applications. The pilot key does not allow capture.

![Zapper, navigation pad and image taken in mpv](images/zapper.png)

## 03 · Select multiple folders

**Example: add a collection that is not yet assigned to any channel.** Copy the videos to `Archives/Voyages` under the root of the media library or mount the support from **Library → Storage**. Finish the draft, then choose **Library → Scan → Refresh folders**. Once the search is complete, open **Programming → Channels**.

1. Choose the channel in **Edit channel**, or create one with **+ Channel**. The number must be unique between 0 and 999. The name is limited to 36 characters.
2. Under **Channel folders**, open **› Archives** and then **› Travel**. The path, subfolders, the number of videos and up to eight tracks appear. **↑ Up one level** returns to the parent.
3. **Replace** uses the open folder as the only source. To keep others, go up one level and click on **+ Add** next to `Voyages`. The cross of a folder removes this source without deleting any files.
4. Check the relevant episodes and schedules before confirming a withdrawal. **Save draft** applies the new grid. A new reading of the configuration confirms the recording.

Up to **16 folders per channel** and **32 channels**. The same path present under two nested selections is counted only once in the channel. The browser runs through the declared media root, not the phone disk or the entire system Linux. Symbolic links, hidden elements and `_breaks` are not channel sources. Only folders that the player can browse appear: a private directory of NAS or the system folder `lost+found` of a disk should not prevent the rest of the media library from seeing.

**What if the record's somewhere else?** For a volume or a NAS, declare a new [storage](MAINTENANCE.en.md) profile and then mount it. To move the entire local media library, follow "Other Media Root" in [Installation](INSTALLATION.en.md). The folder selector does not move or copy the files.

![Two sources on the Horizons channel: Horizons folder and Archives/Travel subfolder](images/programmes.png)

## 04 · Episodes, lists and mixed channels

**Any episodes or fixed list?** As long as the selection is empty, the channel uses all the eligible videos of its folders. The first click on **Add** in the episode list goes through manual selection. It's different from **+ Add** in the folder explorer.

- Find a title, add it, and then use **↑** and **↓** to move it. Choose **In order** to follow this list; **Shuffle** mixes episodes. Manual selection accepts up to 1,000 episodes per channel.
- **Remove** removes the title from the list, never the file. Remove the last title or choose **Use all folders** returns to the automatic selection. **Remove channel** also removes its schedules after confirmation, without deleting the videos.
- Open **Exclusion filters** to ignore seasons ( `1, 3` ) or patterns ( `*bonus* ; *bande-annonce*` ). Keep at least one video usable per channel. Check that formats and recursions in **Library → Scan** do not exclude a chosen title.
- To start **Play**, finish the edition, wake up the player if necessary and choose an episode from the saved grid. Confirm: the title restarts from the beginning on the TV.

**Create a mixture in two minutes**

1. In **Programming → Channels**, check **Create mixed channels**, then **Apply TV options**. Collect the desired folders on the source channel.
2. In **Mixed channels**, type the prefix, for example `Mix`, and then the number of new channels. Choose **Generate draft**. The wizard distributes the videos of the folders, not just the manual selection of the source channel.
3. Check the proposed channels, numbers and titles, then **Save draft**. The wizard does not overwrite the original channel. An unrecorded draft can be abandoned with **Reload draft**.

The generator accepts from 1 to 16 new channels within the limits of available seats, at least one video per channel and a total of 4,000 titles per generation. The lists produced are fixed. A new video does not enter without a new selection. Disable the wizard does not remove the created channels.

### Smart library · 1.6.0

In **Library → Catalogue**, choose **Enable and scan**. The local scan runs on subsequent indexing and after restart. Disable it to stop reading without deleting results. Originals are never changed. SHA-256 compares the full contents of same-size files; run the first scan off-peak. Warnings from `ffprobe` do not replace full decoding. Missing episodes are inferred up to the last known number, not the season finale.

Open a video to inspect tracks and add tags, collections, a poster, banner or backdrop (JPEG up to 64 KiB each). Images share the local cache. Name combined filters to reuse them on the player. Recognized opening chapters offer **Skip intro** on the web remote when playback controls are enabled. Manual times in seconds override chapters. Skipping is never automatic.

Under **Programs → Channels → Dynamic channel**, combine Animation with the years 1990 to 1999, for example. Preview before exclusions, apply the rule and save the draft. A rule replaces a fixed selection. Enable automatic video discovery for hands-free additions. The date added is the first indexing from 1.6.0 onwards. Language uses the scanned track code; Unwatched relies on history.

## 05 · Plan your week

**Example: the first episode on Saturday and Sunday at 10:30 a.m.** In **Programming → Schedule**, click on **+ Time slot**, set **Start time** to `10:30`, choose **Weekend**, channel and title in **Program**. Finish with **Save draft**. You can also check every day or apply **Weekdays** or **Every day**.

**Follow channel** uses the channel’s playback mode. A specific episode starts from the beginning. Scheduling uses the player’s local time and never wakes it. Without an end time, only the start is fixed. With an end time, even after midnight, choose whether to cut on time or let the video finish. A trailer from the same channel can play beforehand if its duration is known. Local interludes can fill gaps of up to five minutes if they fit.

The schedule accepts 96 entries. Drag a show onto an hour or select it by keyboard or touch to set the minute. Moving a recurring day changes it every week. A specific date overrides overlapping repeats unless locked. Two dates or two repeats cannot overlap, even across channels. Unlock and save before editing or removing a locked slot.

Use the draft generator to copy a day or week or plan an automatic week, a themed evening, a marathon, holidays or seasonal episodes. Preview the dates and titles, add them to the draft, then save. A marathon follows channel order; a themed evening follows selection order.

![A weekend appointment in the typical week](images/horaires.png)

### View the grid and find an episode

In **Programming → TV schedule**, choose one of the next 14 days and move in three-hour steps. **Now** returns to the current time. To export one channel, choose 7 or 14 days and **Export as XMLTV**. The file starts now, not on the displayed day. Try 7 days if the forecast is incomplete.

Select a program to display its record under the grid, with the image and summary available. The slots too short for a button are in menu **Programming** under the name of the channel. The name of the channel and **Watch channel** allow you to zap immediately, without scheduling an appointment.

**≈** marks an estimate. **◆** marks a break whose known duration is included. Pauses, channel changes and new measurements can shift the forecast. With history enabled, replay starts a previously broadcast title from the beginning if it is still available. **Back to live TV** accounts for elapsed time. Clearing history also clears the replay list, not the videos.

![Demonstration TV Grid in Chrome with local test videos](images/epg.png)

Searching the banner accepts several words without accents, for example `depart planetes`. It groups pages and settings, channels by number or name, current programs and videos. A video result opens its file; a channel result allows you to zap.

### Configuring the diffusion

With admin access, open **Programming → Broadcast settings**. Choose the channel number for rotation, clippings and logo. The playback, history and screen time commands concern the entire player. Use **Save broadcast settings**: these settings are not part of the channel draft. Sending and deleting the logo are immediate.

**Chronological order** completes each series before moving on to the next. Example: A S01E02 → A S01E10 → A S02E01 → B S01E01. For movies, the ranking uses the names of folders and files (2 before 10), not the release date TMDB. This mode ignores the priority of unseen, without deleting the history. It does not reset the playback to zero.

**Existing order** keeps the previous behavior. **Reshuffle every cycle** changes the mix at each cycle. **Balanced rotation** alternates the series, **In blocks** channels several episodes of the same series, **Interleaved chronology** interlaces the series by following the season and episode numbers. **Avoid repeats** space reruns within the limit of the available files. Except in strict order or chronologically, with active history, **Prefer unwatched episodes** gives priority to the episodes still to be discovered.

The frame under **Rotation** shows up to eight titles of the channel with their number in the original list. This is not the position of the direct: see **TV schedule** for schedules. The setting **Branding** shows the name or PNG of the channel with the selected position and opacity. In **Playback and tracking**, try jumps, audio offset and resume on an example at 12 min 30. Previews do not change the playback. Uploading and deletion of the PNG are immediate.

![Overviews of rotation, dressing and recovery in Chrome](images/policies.png)

The following options are disabled at the start. Activate only those that interest you:

- **Custom breaks**: Drop the clips in `_breaks` or its subfolders, then update the library. Choose the folder, frequency in episodes, jingles, maximum number of clips and durations. The minimum is a target according to the available clips and their known duration; the maximum interrupts the clipping. Without customization, the general setting remains applicable unless you check **Ignore global interludes on this channel**.
- **Show logo or name**: Choose the corner and opacity. Without PNG logo (640 × 360 maximum, about 67 KB), the name of the channel serves as a dressing.
- **Playback controls**: Since **Live**, pause, resume, move or step back from the selected number of seconds, repeat or change the episode. The audio shift is stored in milliseconds. Match the keys of your choice in **Player → Remote control**; the existing associations do not change automatically. In streaming, return to a channel joins the direct.
- **Local watch history and resume**: Find the episodes started in **Live → Continue watching**. **Library → History** presents the progression, dates and statistics by series and channel. Mark an episode seen or not seen, or erase history. Disable tracking does not erase data already recorded.
- **Limit viewing time**: Set the minutes and the week and weekend allowed ranges separately, at the player's local time. Example: `08:00-11:00,16:30-20:00`. Set the reset and warning. Breaks, jumps and interludes do not consume the budget. Upon expiry, the player will be on standby, possibly at the end of the episode started. The remaining time is visible in **Live**. The 15 or 60 minute exemptions are temporary and cancelable in **Broadcast settings**.

**Channel identity.** Choose Vintage 70, VHS 80, TV 90, Satellite 2000, Modern or Custom. The preview does not affect playback. Pick a font and accent or use seasonal colours. Enable the badge to pulse the PNG or channel name. The banner appears when changing channels or pressing Info. The next show is announced in the final 30 seconds if the duration is known.

The opening clip comes from `_breaks` and plays for up to 15 seconds when tuning in. Wipe and tuning are visual effects. When no show is available, choose a test card or sign-off screen and a message of up to 48 characters. Turn the theme off to restore the usual display.

After scanning, choose a video or audio file (WAV, MP3, FLAC, M4A, OGG) from `_breaks` for the opening. Audio files are excluded from automatic interludes.

## 06 · Enable the 12 TV options

All are **Deactivated at the start**. Check a function to see its effect on the target. **Preview** allows you to compare the checked options or return to **Test pattern only**. The programs are fictitious: the preview does not control the TV and does not connect the voice service.

**Apply TV options** activates without restarting all the pending choices, including those of the other pages indicated in the confirmation. They are kept by changing page and remain independent of the draft. **Reload TV options** allows to abandon them after confirmation. This button also rereads the status of the voice.

| Option | Adjustment page | Utilisation |
| --- | --- | --- |
| Illustrated guide | Player → TV View | Show 4 or 6 channels per page, with or without a synopsis of the selected programme. |
| Mosaic | Player → TV View | Show 4 or 6 local thumbnails per page, labelled with the channel or programme name. These are not simultaneous streams. |
| Teletext | Player → TV View | Classic or amber palette, regular or large text. Use ↑ ↓ to browse channels and ← → to page through current and next programme summaries. |
| On now | Player → TV View | **Now** or `KEY_EPG`: program of each channel. |
| Up next when switching channels | Player → TV View | Automatic headband with current and next title. |
| TV episode picker | Player → TV View | **Episodes** or `KEY_F2`: choice in the pointed channel. |
| Ads and jingles | Programs → Chains | A local clip between two episodes. |
| Remote CRT profiles | Player → Image | **CRT** or `KEY_F3`: temporarily change the rendering. |
| Bedtime mode | Player → Standby | **Bedtime** or `KEY_F6`: schedule or cancel standby. |
| Create mixed channels | Programs → Chains | Generate lists to check. |
| Detect new videos | Media Library → Analysis | Double automatic change check. |
| Remote voice control | System → Integrations | Optional voice control after account configuration. |

![TV display: headband, volume and settings](images/options.png)

## 07 · Show the illustrated TV guide

In **Live**, press **Guide**, or use the assigned key on the remote control. The menu appears on the TV. The mosaic appears directly if the illustrations are ready. If the first rendering exceeds 350 ms or if the load fails, the guide remains in text mode until it is closed to avoid alternating between the two presentations. Close and reopen the guide to try again the mosaic. The button **Now** opens another view: the list of programs by channel. The arrows run through the mosaic, **OK** opens the channel. To view its episodes without zapper, place on its tile and then press **Episodes**. The menu closes after about a minute without interaction.

Try each view in the preview even when it is off. Each has its own settings. Once applied, **Guide** (`KEY_HOME`) cycles through enabled views in the order above, then closes the menu.

The mosaic adapts the size of thumbnails to the number of channels: 2 × 2 for four, 3 × 2 for six. The counter indicates the page. Details under the selection and the progress bar use the information available on the player.

![Example Studio calculated with the TV rendering engine and demonstration thumbnails](images/guide-preview.png)

![Mosaic TV with illustrations of the six demonstration channels](images/mosaique.png)

**Put his own illustrations.** Place `tile.jpg` or `tile.png` near the video, in the seasonal or serial file. The player searches first near the episode, goes back to the library and then tries the channel folder. This allows to have different illustrations on a mixed channel. Without an eligible file, a numbered thumbnail is produced locally.

```text
/srv/nostalgiabox/media/
├── Videos/
│   └── Premier.mp4
├── Horizons/
│   ├── tile.jpg
│   └── Saison 1/
│       ├── 01 - Le grand départ.mp4
│       └── 02 - Tous à bord.mp4
├── Archives/
│   └── Voyages/
│       └── Carnet de route.mp4
└── _breaks/
    └── Jingle.mp4
```

For example, use a landscape image of 1,280 × 720, with the subject in the center. Oversized images (more than 8 Mio, more than 8,388,608 pixels or a side greater than 8,192 pixels) and symbolic links are discarded. No poster download is required.

## 08 · See what’s on now

**Now** displays the list of channels with the current program or the one you would find by selecting them. The active line indicates the channel you are looking at. With the arrows, choose another line and then **OK** to zap. Use **Back** to close without changing the channel.

![TV guide to current programmes](images/direct.png)

The guide is built from your videos. It is not a radio channel guide or an EPG file provided by the Internet. **Resume per channel** finds the stored point. **Simulated continuous broadcast** calculates the emission from the clock; as long as the length of a file has not been measured, it is an estimate.

**Zapping**, activate **Up next when switching channels** to read the current and next titles. The preview does not consume an episode of the random list. A manual change, schedule or new grid may change what will actually be released. Bands are distinct from the guide and volume keys.

**Quick troubleshooting.** If **Now** does not respond, check that this specific option is checked, that the TV is awake and that the transition is completed. In a VM profile `headless`, the video is decoded without a display surface: the video capture alone does not allow you to see the guide.

## 09 · Select an episode on TV

1. Activate **TV episode picker**. Since normal playback, **Episodes** displays the titles of the current channel. From a guide, the button uses the highlighted channel, even if it is not the one you are watching.
2. Go up or down to choose a title. Use left or right to move from one page to another if the list is long. **OK** starts the chosen episode. **Back** returns to the parent guide or to the play.
3. If the player says "Unavailable Episode", check the support and exclusions. In **Library → Scan**, update the folders and then save. An absent episode is not replaced by an arbitrary path.

![Selector of episodes on TV, with active title highlighted](images/episodes.png)

**Advertising and jingles.** Place your short clips in `_breaks` under the media root. After updating, check the clip counter in **Programming → Channels**, activate **Ads and jingles** and apply. At the natural end of an episode, the intercal player a clip, then launches the scheduled episode. The clips pass in turn. There is no insertion at each zapping or external advertising control. A blocked cut is limited to five minutes.

**Bedtime mode.** Press **Bedtime**. If the episode has 25 minutes or less left, the player enters standby when it ends. Otherwise, or if the duration is unknown, the timer runs for up to 15 minutes. If playback ends naturally sooner, standby can start earlier. Press again to cancel the timer. Changing channels does not cancel it. The timer never shuts down Linux.

## 10 · Map infrared remote buttons

Learning refers to key codes Linuxdsun **dedicated receiver** configured on the player, e.g. a FLIRC. It does not reprogram the receiver and does not record raw infrared signals. If two buttons emit the same code, first assign them two separate codes in the receiver.

**Any code received?** Test a known key, then restart the listener for the new button. If only the button remains silent, program it in the FLIRC software on a free keyboard key before starting again. To get OK directly with the default settings, select **Enter** in FLIRC and then press this button. Do not delete the rest of the associations. If no button responds, check that the receiver is opened. A key received ( `KEY_…` or `BTN_…` ) without action appears provisionally in the list; it is stored only after recording.

**Button not responding?** Test a working button, then the new one. Start a separate listening session for each. If only the new button goes undetected, select an unused keyboard key in the USB receiver software and press the physical button. For confirmation, choose Enter (`KEY_ENTER`). Use manual learning without resetting the receiver to keep existing assignments. Reconnect the receiver, check that it is open and start listening again. Typing a code in Studio does not program the receiver.

**OK / Validate.** In **Player → Remote control**, click **Listen for a key**, press a free button, choose **OK / Confirm** and click **Save key**. Do not select the watch key.

**TV guide and association.** Activate **Illustrated guide** in **Player → TV display**. In **Player → Remote control**, choose **Mute** (default), **Info** or **Disabled**, then **Save shortcut**. During playback, off menus, hold the button for three seconds and then release to open the Guide. A brief press on Muet cuts or restores the sound. On standby, the same long press opens the association. On the role selection screen, it validates the choice. If the receiver emits several clicks instead of a hold, assign a free button to **OK / Confirm**.

**Key mappings** displays one line per recognized code, even without customization. « 0 Studio · 0 YAML · 57 by default » means that 57 keyboard codes have a default action, not 57 buttons have been detected. Infrared button → keyboard code associations remain in the programmable receiver. **Show codes by action** allows them to be grouped by function. The `keyboard_name_filter` filter selects the receiver; it does not describe its physical buttons. **Studio** is given priority on `input.key_overrides` ( **YAML** ), then on action **Default**. To identify a button without changing it, use **Listen for a key** and do not click on **Save key**.

**Standby / wake** pauses or resumes playback without shutting down. Search for standby to see the assigned keys. If player volume control is selected, `power_off_on_min_volume` is enabled and `power_off_command` is empty, pressing **Volume −** again at zero while not muted also puts Studio on standby. A local shutdown command can change this. **Quit player** does not shut down Linux.

**Power off the device (optional FLIRC feature).** Close the guide or mosaic first. If the card offers power off, hold a standby button for **3 seconds** and release it at the prompt. Wait for the countdown on the TV. To confirm, **press the same button briefly within 10 seconds**. Never confirm if there is no message on the TV. Any other button or a timeout cancels the request. To test without shutting down, let the countdown expire. Neither the web remote nor HDMI-CEC can confirm. A short press normally toggles standby. After a full shutdown you need a way to restart the device.

1. Open **Player → Remote control**. Check the status of the receiver. Click on **Listen for a key**, then press the button once in the **15 seconds**. The captured key does not execute its old action during learning. **Stop listening** stops the request.
2. Check **Linux code**. For example, use `KEY_F4` for a free button. If the code is known, enter it manually. Choose **TV action** → **Illustrated guide** and click on **Save key**. Also activate the corresponding option.
3. Test the button. In **Key mappings**, **Edit** resumes the line; **Restore** removes the customization and makes the basic function. The action **Disable** neutralizes the key. Assignments remain after restarting.

![Example of customization of KEY_F4 as an illustrated guide](images/telecommande.png)

Apart from the menus, the up/down arrows change the channel and left/right adjust the volume. In a menu, they move the selection. `KEY_OK` and `KEY_ENTER` validate; `KEY_BACK` returns back or recalls the last channel. Avoid `KEY_ESC` and `KEY_Q` output keys for current functions.

If **Listen** is unavailable, check `keyboard_name_filter` or `keyboard_devices`, the account rights on the receiver and module `evdev`. The received code expires on the player side after 30 seconds; only an explicitly recorded assignment becomes permanent.

**Export** saves only custom assignments from Studio in `nostalgiabox-ir.json`. It is neither a copy of the receiver nor a backup of the YAML file. Before d-**Import**, export your current settings. Check the proposed changes: confirm replaces Studio assignments; an omitted key returns to its YAML definition or default.

## 11 · Adjust the picture and CRT profiles

In **Player → Picture**, choose **No CRT · original colors**, **Soft CRT**, **Arcade**, **VHS tape**, **Black and white**, **35 mm film**, **Cartoon** or **Portable TV**. Each profile adjusts the effects and colors, without touching the format or transitions. The focus is indicative: the TV only changes after **Save draft**. **Frame in 4:3** retains the proportions by adding bands.

The curvature and corners draw the tube; the vine-making darkens the edges. Set the scanning lines, RGB phosphoruss, halo, blur, grain and color offset separately. Then adjust brightness, contrast, saturation, gamma and tint. For an unpowerful device, start without effect and gradually mount. Disabling the tube keeps the values.

At the top of **Player → TV display**, the screen reacts to font, text color and volume points turned off, and halo. Click on **Banner**, **Volume and message** or **Switch channels** to test the durations; zero second keeps the blindfold or volume displayed. **Still view** unites the banner and volume. The guides are generated with the TV engine and fictitious programs. The animation of the effects and the texts remain simulations, not television captures.

**Retro fonts included.** In **Player → TV display**, choose a font and compare the banner, numbers and volume on the offline preview.

- **Arcade and pixels**: Press Start 2P, Silkscreen, Jersey 10 and Tiny5.
- **Terminal and VHS**: VT323 and Share Tech Mono.
- **Generics**: Audiowide, Faster One and Rubik Mono One.
- **Manuscripts and groovy**: Pacifico, Lobster and Modak.
- **Lines, relief and contours**: Monoton, Bungee Inline, Bungee Shade and Bungee Outline.

The menu only offers fonts available on the player. Private fonts already recognized remain usable. The browser receives previews in image, never font files. If a selected private font disappears, the player returns to VT323 at boot without losing your channels.

The retro fonts and their SIL OFL 1.1 licenses appear in `nostalgiabox/assets/fonts/`. The files come from [Google Fonts](https://github.com/google/fonts/tree/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl), with [static version of Tiny5](https://github.com/google/fonts/tree/f265cc2d8e08067dac782ba633458b97661ab85d/ofl/tiny5) for the TV rendering.

In **Player → TV display**, choose the **No effect**, **Static** or **Digital glitch** transition, its duration and the maintenance of the image without effect. In **Picture**, **Reset aspect ratio and transitions too** returns the effects, colors, framing and transitions to their starting value in the draft. Check both pages before saving.

**Remote CRT profiles** temporarily scrolls Soft Tube, VHS, No filter then Studio. A modification in Studio or deactivation of the option makes the setting saved. This shortcut does not replace the permanent profile or audio output.

![Image: focus, presetting, framing and tube filters](images/image.png)

## 12 · Configure playback, audio and networking

**Player → Reading.** Choose the starting channel and, in recovery mode, the possible priority to the last stored channel. The modes are **Resume per channel**, **Start at an offset** and **Simulated continuous broadcast**. The minimum and maximum offsets apply to new episodes out of recovery and continuous diffusion. In **Programming → Channels**, leave the seed empty to change mixture at each start.

**Player → Sound and subtitles.** Set start volume, no volume, output, preferred audio track and subtitles according to available tracks. Test **Automatic** after changing hardware. In **Player → Standby**, the minimum volume watch requires additional zero support on the remote control. An old locally configured system shutdown command can remain a priority. Under **Player → TV display**, choose font, colors, halo and message duration.

**Player → Reading.** Adjust the cache in seconds and its memory limit. The next one's preload is for recovery. The restart after blocking and the backup interval are separated. In **Library → Scan**, **Include subfolders** and the extensions apply to all channels. Check that none becomes empty.

**System → Backups → Portable configuration.** In administration, save the draft and TV options and then choose **Export settings**. On the new player, prepare the media and go to standby. With **Import and preview**, check the channel names and options before confirming. **Preview settings from before the last import** allows you to return to pre-import settings. See [Scope of transfer](MIGRATION.en.md).

![Export and import of settings Studio](images/backups.png)

**Restore previous version** cancels only one local edition of the player's channels, schedules and settings. This operation can change the current program. It does not change the software, video files, keys, TV options, or keys.

![Player: Boot, cache and save positions](images/settings.png)

**System → Network**. Administrators: select Ethernet or Wi-Fi, then DHCP or static IPv4. For a static address, enter a free private IP, mask and optional gateway and DNS servers. The metric sets route priority.

- **Automatic HTTPS access**. Use `NBX_BIND=auto` instead of a fixed address to start without Wi-Fi. Studio tracks private IPv4 addresses of active Ethernet and Wi-Fi adapters across lease changes. Keep `NBX_ALLOW` restricted. Reserve the addresses and include them in the certificate; it is not regenerated automatically.
- **Additional HTTPS access**. From the primary address, confirm another active private IPv4 address. Reserve its lease and check the certificate for both addresses. Allowed clients stay the same. The primary IP is still needed at startup. A new lease does not move access to a different IP.
- **[IPv4](INSTALLATION.en.md)**. Test outside playback with another way to connect. The adapter reconnects: check the new address and certificate before confirming within 120 seconds. Without confirmation the service attempts to restore the previous settings. DHCP may assign a different address.

## 13 · Track playback and new videos

**System → Information** refreshes every five seconds when the tab is visible. **Refresh** requires an immediate reading. The top indicates the broadcast and its progression during playback. This consultation does not wake up the player. A dash indicates an unavailable measure, not a zero value.

**Library** totals the episodes of the channels: a video shared by several channels can count several times. Compare the definition, format, decoding, buffer and lost images. On a network source that smacks, compare the same file locally before increasing the cache. Available sensors depend on the card and system. **External mount** does not guarantee that every NAS responds; see **Storage** for details.

![Reading record, channels, machine, connections and versions](images/information.png)

**Library → Scan → Detection of new videos.** Once this option is enabled, the player compares two stable scans to about one minute d'interval before applying a change. Let the copy finish. Manual lists remain fixed and the option does not create a channel for each new folder. A missing sharing should not empty a current channel. If the editor was already open, reload it after saving your draft.

For an immediate result, run **Library → Scan → Refresh folders**, check the titles then **Save draft**. Leave 15 seconds between two requests. The recognized formats are MP4, MKV, AVI, M4V, MOV, WebM, MPG, MPEG and TS, subject to the d-extension filter and decoder. Place the files in a root subfolder. The catalog accepts up to 30,000 entries covered under the first level folders and 16 additional levels. Beyond, reduce the root or distribute the collections before restarting the search.

### Find or correct a film

In **Library → Catalog**, each video occupies a line. The title, year and episode number are deduced from the name if possible. Extracts and resolutions remain accessible. Filter by year, genre or status of the file. In **Details → File**, you can check the full name before making a correction. A correction is local: it does not rename the video and does not change the schedule.

A card can receive a JPEG poster (up to 64 Kio). Emptying the poster cache preserves the files and video files. In case of unavailable source, the latest known catalogue is used for consultation, not for reading. Studio does not question TVDB or IMDb.

**Automatic metadata** → **Enable**: Confirm online searches once. No account is required. The player processes the videos already indexed and then the new files after analysis, even the browser closed. To detect additions without intervention, also activate **Detect new videos**. The gateway sends the deduced title, year and episode number when they are known, never the full path or video. A deduced title can come from the name of the folder. Disabling searches keeps the records and does not recall a request already party.

Recognised extracts, offline sources and already saved records are excluded. Uncertain results remain unaltered; temporary errors are retrieved. Filter **Automatic metadata** distinguishes automatically recorded results from manual corrections. Fields and language depend on the source. **Incomplete details** allows you to spot videos missing the summary or genre. To correct a file, modify it and save it: it will not be replaced by a later processing.

**Sources without key.** For a film, [Wikidata](https://www.wikidata.org/) provides structured data in French (CC0), including a often short description, without a poster. For an episode, [TVmaze](https://www.tvmaze.com/) provides, on availability, the title, the summary sometimes in English, the date, the duration, the genre and a serial poster. Texts TVmaze are converted into plain text and can be shortened; data and adaptations are under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The reference of the record indicates the source. A known year must correspond. Otherwise, only one single title among the exact matches is accepted. For a series, also indicate the season and number, e.g. `Sherlock (2010)/Saison 1/02 - Le Banquier aveugle.mp4` or `Sherlock.S01E02.mp4`.

**TMDB is optional.** If a key is present, Studio tries first TMDB. In the catalogue, **TMDB metadata language** defines the language of the next manual and automatic searches for all users of the player. French is used by default. Existing records are not rewritten. To change the language of an existing file, restart a manual search and check the result before saving it. Some translations may be missing from the provider. Age classifications remain French. At the top of **Catalog**, open **TMDB · add an API key**. With admin access, enter the API v3 key or the TMDB token and then choose **Save key**. The value remains on the player and does not display any more. The registration does not check the online key. **Remove key** keeps the records. If the key is managed by the system, it is priority and only the system administrator can change it.

In the record, **TMDB search title** and **Year (optional)** take the values of the record without changing them. Choose **Movie** or **TV series**. For an episode, check its number in the record (e.g. `S01E03` ) and use the first broadcast year of the series. Click on **Search TMDB** or press **Enter** in a search field. Without result, the title is selected: correct it or erase the year, then press **Enter** again.

Only one result pre-fills the record and loads the poster if it is available. If there are several, click on the one that is suitable. The fields and the poster modified by hand since the opening of the record are kept. If the details are unavailable, choose another result or restart the search. Check the information, then click on **Save details** to keep it. Application to other episodes remains optional.

Opening a record does not start a search. Without activation of the automatic data records, updating the folders makes no request to the suppliers. You can always manually enter the fields on a box whose local database is available.

## 14 · Mount a NAS share or locate a USB drive

**Library → Storage** indicates the **Mounts detected by the player** in the media folder: local path, type (e.g. SMB / CIFS) and mode of assembly. A partition already mounted by Linux remains usable even without profile Studio. Only the **Managed profiles** allow to act on a medium. To review the status, click on **Refresh**. Initial preparation is done on the machine: see [political and rights](MAINTENANCE.en.md). The interface does not request the password of NAS.

1. On the profile map, check the source and destination. Click on **Mount** and confirm. Wait for **Mounted read-only**. If a point is already occupied or not compliant, do not force its dismantling.
2. Refresh folders in **Library → Scan**, then open the profile name in **Programming → Channels**. Select its sub-tree, save and run a title. Mounting the disk does not automatically link to a channel.
3. On an authorized USB profile, choose **Enable reconnection**. Preference is retained for volume identifier and UID. Agent checks its presence on startup and about every 15 seconds. To also update titles, activate separately **New videos**.
4. Before removal, put the player on standby and wait until the analyses are completed. **Disable reconnection** → **Unmount** → wait for confirmation. If the support is busy, stop the playback that holds it. Another disk is not automatically accepted instead of the previous one.

If the source wizard has been activated instead of the conventional profiles, choose an authorized medium, test the playback, then specify a name and connection mode. Remove a configuration does not delete videos. A system-managed mount that is accessible in host writing cannot be dismantled by Studio, even if the player sees it as read-only.

In the wizard, mounting an approved USB drive checks read access and saves it in manual mode. You can mount or unmount an approved, protected system share without adding it to Studio. Detection alone does not grant control.

![Demonstration Profile Maps SMB, NFS and USB](images/storage.png)

The agent does not install server sharing and does not format media. In VM, check the USB transfer. An absent profile is different from an absent support: the former is a policy issue, the latter is a hardware or connection issue.

## 15 · Choose the right update procedure

**System → Updates → Player.** The version and the installation mode concern the current drive. A copy without a Git repository is upgraded by deploying a new archive, preserving configuration and data. A clone present elsewhere does not update this copy.

**See branches and releases GitHub.** The proposed repository is `Flobul/NostalgiaBox-Studio`. If GitHub reports it privately or unobtainable, Studio does not automatically switch to another project. Choose a repository and then launch the consultation. Select a branch to see the date of its last commit, even without release. Releases are common to the repository. This consultation does not install anything and does not allow a new update profile.

**Warning: Installing the original `landonbtw/NostalgiaBox` project instead of Studio removes the web interface.** The viewer does not change the player.

**Profiles Git.** Select **Clone folder**, **HTTPS repository** and **Source branch** from the approved combinations. For your fork, add the profile in `/etc/nbx-maint/policy.json` as explained in [Maintenance](MAINTENANCE.en.md). **Check version** compares revisions without replacing the player files. Check IDs and number of commits. **Apply this version** requires confirmation. A modified clone or divergent history is refused. After success, restart the player locally to load the new version. The panel and preferred components remain separate.

**Operating system.** The number of known updates comes from local data. **Technical details** groups their date, versions and the package list. In mode **Consultation only**, Studio can't install anything. Otherwise, click **Check for updates** to get a proposal without installing anything. Check the result and confirm **Apply Linux updates**. Services can restart: let the player turn on. Studio doesn't restart the machine automatically.

Only one job at a time. A preview is valid for a maximum of ten minutes, for a single confirmation. If the connection falls, use **Refresh** to check what actually happened before starting again. Even without the agent, **TV picture** works with the admin key.

![Updates, fork selection and true JPEG capture; APT disabled in this example](images/updates.png)

## 16 · Integration and troubleshooting

**Voice control.** The Google Home bridge uses Sinric Pro, an optional external service. Set up the TV device, module and three local keys as described in [Integrations](INTEGRATIONS.en.md). Enable the option under **System → Integrations**, apply and confirm the connection. Link your account in Google Home. Request a specific volume and check **Switch channels**. The player also supports standby, wake, mute and channel selection by number. Supported phrases depend on the service.

**External piloting.** Open **System → Integrations → Local API**. Your player's address and HTTP examples, Jeedom (Script PHP block) and Home Assistant (REST command and `secrets.yaml` ) are included. The **Download the Jeedom kit** button provides the PHP client and the public certificate. Transfer the driver key indicated by `LoadCredential=automation:` to the player (e.g. `/etc/nbxweb/jeedom.token` ), never the admin key. Have the player's HTTPS certificate recognized by your home server. Start with `GET /api/state` before sending `POST /api/command`: the volume example returns the sound to 25%. The `mute` and `standby` commands reverse the status; after an exceeded time period, reread it before retrying. This right does not allow you to change the channels, take a capture, or run an update. See [Integrations](INTEGRATIONS.en.md).

| Symptoms | Action to be tried first |
| --- | --- |
| No access from the phone | Check the IP of the player, port, certificate and list of accepted customers. The initial configuration only listens to the local loop. |
| Key denied or limited access | Use the admin key. Do not paste it into URL. After renewal, reconnect. |
| File missing | Check the mounting point, the player's rights and the root. Finish the draft, then update the folders. |
| Registration refused | Check empty numbers, days, exclusions and channels. In case of conflict, write down the draft before reloading. |
| No capture | Wake up the player, run a program, wait until the transition is over. The profile without screen can provide video alone. |
| A key doesn't react | Check the receiver, its code Linux and associated TV option. Try the same command from Zapper. |
| Maintenance unavailable | Check the agent, his rights and his local policy, then **Retry**. The other tabs do not depend on it. |
| A setting has disappeared | Verify which page the saves and if another session has saved. View **System → Backups** before replacing the data. |

**Before migration**, save configuration, positions, IR assignments, profiles and media separately. The complete procedure is in [Migration](MIGRATION.en.md).
