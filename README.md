# Work Glance

A Windows tray icon that opens a popup of every Claude Code project at work: the steps, the progress, what is running now, and your plan usage.

![Work Glance on the PC and on a phone](preview/Phone%20view.png)

## What it does

- Lists each open project with its steps and progress.
- Turns the tray icon red when Claude is waiting for you.
- Shows the 5-hour and weekly limits. The Claude desktop app saves these numbers only now and then, so they can be some minutes old.
- Shows the same page on a phone on the same network. The link is not encrypted, so use it at home or at work, not on public Wi-Fi.

It only reads files that Claude writes on the PC.

## Run it

Needs Windows and Python with tkinter. No other packages.

```powershell
pythonw "Work Glance.pyw"
```

## Test it

```powershell
python -m unittest
```

## Build the setup file

```powershell
python installer/build.py
```

This writes `dist/Work Glance Setup.exe`. The file is not signed, so Windows may warn before it runs.

## Product film

The film is made in code with Remotion. The finished videos are in `video/out`, and [video/LAUNCH-FILM.md](video/LAUNCH-FILM.md) explains how it is made.

## License

The code is under the [MIT license](LICENSE). The license does not cover the logo or the finished videos.
