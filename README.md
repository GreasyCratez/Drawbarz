# GreasyCratez Drawbarz 0.1.0

![Drawbarz](docs/screenshots/drawbarz.png)

Standalone instrument • own skin • standard MIDI • version 0.1.0, 22 December 2026

A tonewheel drawbar organ with a spinning speaker cabinet, for Akai MPC standalones. Ninety-one tonewheels turn all
the time; a key switches nine of them onto its manual, each at the level of its drawbar. Two manuals of nine
drawbars, two bass pedal drawbars, key click, leakage, single-trigger percussion, scanner vibrato and chorus, a valve
preamp that growls when the swell is open, and a two-rotor cabinet with slow, fast and brake.

It is our own instrument in the style of the classic electromechanical console organs and their rotary cabinets.
Nothing is sampled. The engine is written from the published facts about those organs (gear ratios, footages,
foldback, how the percussion and the scanner work); no code comes from any other organ.

## Status (honest)

- **Released: 0.1.0, tested on an MPC Key 61 (MPC OS 3.11).** Not tried on a 64-bit MPC.
- Engine probe (`tests/probe.cpp`, run by `tools/build_all.py`): A plays 440.000 Hz and every key its own wheel; the
  wheels sit within 2 cents of equal temperament (the top seven 1-2 cents sharp, as on the real generator); a drawbar
  step is 3.0 dB; all nine footages sound; both foldbacks; percussion is 53 dB down after 0.7 s (Fast), does not
  strike again while a key is held and does after all keys are up; Key Click 100 puts 30 dB more highs on a key's
  start than 0; the scanner bends the pitch +-7 cents (V-1) to +-24 cents (V-3); the horn reaches fast in about a
  second and the drum follows, brake stops both, the mod wheel and the pedal change speed; a 6 kHz tone through the
  valve leaves its folded overtones under -90 dB and Drive 0 is clean; Split + Bass plays the pedals from the left
  hand; every program finite, under full scale, balanced and silent after its keys are up; a random stress run at
  44.1 / 48 / 96 kHz with blocks of 1 to 512.
- SDK validator 0 errors / 0 warnings, host simulator 19 passed / 0 warnings / 0 failures, preset report PASS, logo
  check PASS, native + arm32 + arm64 builds, all five pages' previews looked at, desktop editor snapshot 5 tabs ok.
- **By ear, not measured against hardware:** percussion times and level, scanner depths, every depth in the cabinet.
  Nothing has been compared with a real organ.
- A drawbar is pulled *down* with a finger (the skin uses a clear inverted knob over each one). Tapping the cabinet's horn
  or drum picture shuts that rotor off.
- **The skin is heavy:** its film strips unpack to 36 MB and its pages to 16 MB. Loading may take a second or two.
- The 27 programs were levelled by measurement (-19 dB RMS for a held chord). `python tools/build_all.py --wav`
  writes one WAV per program to `build/demo/`.
- CPU on the PC: five keys of the first program use about 1.3 % of one core; the heaviest case tried (ten keys,
  every drawbar out on both manuals, both drives, all 91 wheels) 1.5 %. The MPC's processor is several times slower;
  no hardware figure is claimed. Ten seconds after the last sound the organ sleeps.
- Not there: a BENT page, MPE, a desktop `GUI*.json` layout (the MPC software shows the touch skin scaled), a
  drawbar CC map / ROTO-CONTROL setup.

## Pages

| Key | Page | What is on it |
|---|---|---|
| 1 | **UPPER** | The nine upper drawbars (pull down = louder), Rotor (Slow / Brake / Fast), Drive, Swell, the four percussion tabs (On, Volume, Decay, Harmonic), the vibrato / chorus selector and its Upper tab, and a window on the horn and drum (tap either to shut that rotor off; its sound still plays, unmoved; no Q-Link) |
| 2 | **LOWER** | The nine lower drawbars, the two pedal drawbars (16', 8'), Pedal Sustain, Manuals (Upper Only, Split, Split + Bass, 3 Channels), Split Point (shown on the keyboard), Upper / Lower Octave |
| 3 | **TONE** | WHEELS: Key Click, Leakage, Wheel Tone, Perc Level. SCANNER: Type (V-1 C-1 V-2 C-2 V-3 C-3), Upper, Lower, Depth. PREAMP: Swell, Drive, Bass, Treble |
| 4 | **ROTARY** | SPEED: Rotor, Slow Rate, Fast Rate, Inertia. CABINET: Rotary on / off, Horn / Drum balance, Horn Tone, Drum (Spins / Stays Slow). MICS: Width, Distance, Doppler, Cab Drive |
| 5 | **ROOM** | REVERB: Reverb, Size, Damp, Volume. TUNING: Fine Tune, Transpose, Bend Range, Width. HANDS + FEET: Mod Wheel (Speed / Swell / Off), Sustain Pedal (Speed / Sustain / Off), Velocity, Hum |

Q-Links: every bank is a column of the MPC's four knobs. On the two drawbar pages a bank is four drawbars side by
side (16' to 4', then 2 2/3' to 1 1/3', then 1' with what sits beside it), because drawbars are a row.

## Playing it

- **Drawbars** are numbered 0 (in, silent) to 8 (all the way out). Registrations are written the usual way:
  `88 8000 000` is the first three out.
- **Percussion** sounds only on the upper manual and only on the first key of a phrase: play legato and it stays
  quiet, lift all fingers and it strikes again. While it is on, the 1' drawbar is silent (it lends its contact).
- **Rotor speed**: the lever, the mod wheel (past half = fast) or the sustain pedal (each press flips it). Change
  what the wheel and the pedal do on ROOM.
- **One rotor off**: tap the horn or the drum picture (UPPER or ROTARY). Tap again to bring it back. The pictures are
  still. At low Drive the preamp now stays nearly clean on chords; turn Drive up for growl.
- **Growl**: open the Swell, raise Drive, play more keys. Cab Drive (ROTARY) pushes the cabinet's own amplifier.
- **One keyboard, three parts**: Manuals = Split + Bass, then the keys below Split Point play the lower manual and
  the lowest of them also plays the bass pedals. With three MIDI channels: 1 upper, 2 lower, 3 pedals.
- **Velocity** is 0 % by default, as on the real thing (a harder hit still closes the contacts closer together).

## Install

Copy the folder `GreasyCratez - VST - Drawbarz` from the release zip into a folder named `VST2 Plugins` on a drive of the MPC. The MPC needs
MPC OS 3.10.1 or later with Preferences > Enhancements (Beta) > Enable Enhancements and External Plugin Support. It
is an instrument, so it does not run on the MPC Sample.

## Build

`python tools/build_all.py` from this folder (inside `<sdk>/plugins/`, or set `MPC_SDK`). Needs Pillow and NumPy; the
plates in `tools/chassis/` are baked, Blender is only needed to re-bake them (`tools/render_plates.py`,
`tools/render_cabinet.py`, then `tools/bake_parts.py`).

## Changes

- **0.1.0** (2026-12-22): first release.

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord). Made something with it? We love being tagged:
[X @GreasyCratez](https://x.com/GreasyCratez) · [Instagram @greasy.wtf](https://instagram.com/greasy.wtf) ·
[Reddit u/GreasyCratez](https://www.reddit.com/user/GreasyCratez/),
or post it in #show-and-tell on [Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez).

## Licence

MIT, Copyright (c) 2026 GreasyCratez. Fonts: Barlow Semi Condensed and Titillium Web (SIL Open Font License, see
`tools/fonts/`).
