# Trying fixes, with or without Docker

Claude can try a fix with Paraxyte before you use it. Paraxyte makes two copies of your project, changes one, scans
both, and runs your project's own tests on both. Your project itself is not changed.

Scanning never needs Docker. Only the tests do, and you can turn that off.

## Without Docker

```bash
paraxyte setup sandbox computer     # run tests on this computer
paraxyte setup sandbox              # says which way is used now
paraxyte setup sandbox docker       # go back to Docker
```

Connect Claude once with `paraxyte setup claude`, then ask: "Fix this in my shop project and test it with Paraxyte."

**It is not sealed.** The tests can read your files and use the internet, like anything else you run. They do not get
the keys set in your terminal, your home folder's settings, or the project's `.env`. Only use it for projects you trust.

| | On this computer | Docker |
|---|---|---|
| Internet during the tests | Yes | No |
| Your own files | Can be reached | Cannot be reached |
| Python version | The one Paraxyte runs on | 3.12, or the image you choose |
| Limit on memory | None | 2 GB |

## What the answer means

| Answer | What happened |
|---|---|
| It works | The problem is gone, nothing new was found, and the tests pass |
| This change breaks something | The tests passed before the change and fail after it |
| They already failed before this change | The tests fail on both copies, so they say nothing about the fix |
| No tests ran | There are none, or the packages could not be installed. The app may be broken |
| Causes a new problem | A scanner found something that was not there before, even something small |
| Does not solve any problem | The scanners found the same problems before and after |

A fix is only as well tested as your project is. If no test uses the changed code, "it works" cannot see that it broke.

## What it needs

Measured on 29 December 2026, on Linux with 4 processor cores and Python 3.13. A slower computer takes longer.

| Project | First time | After that | Most memory | Packages kept |
|---|---|---|---|---|
| Small Flask app, 2 tests | 9 s | 4 s | 0.5 GB | 24 MB |
| Small FastAPI app, 1 test | 12 s | 7 s | 0.5 GB | 34 MB |
| Small Django app, 1 test | 8 s | 5 s | 0.5 GB | 62 MB |
| haashi, 239 tests | 22 s | 13 s | 0.7 GB | 115 MB |
| Miharu, 290 tests | about 55 s | about 50 s | not measured | 145 MB |

Most of the memory is for the scanners. The tests alone took 0.05 to 0.13 GB in the three that were measured. The
scanners themselves take 236 MB of disk, once.

The first time, packages are downloaded to `~/.paraxyte/tests`. After that they are used again, also without internet. Each
different list of packages gets its own folder, and old ones are not removed. You can delete `~/.paraxyte/tests` whenever no
fix is being tried. It is made again when needed.

## What was tested

With the real scanners and real packages. A script called the connector the way Claude does, and for Miharu it called
Paraxyte directly. Claude itself was not part of it.

- Good fixes were said to work, and fixes that broke the app were not, in all five projects above.
- The project was the same before and after, and the temporary copies were gone.
- Tests that hang are stopped at `scan_timeout` (300 seconds, for each copy).
- Programs that a test starts and forgets are stopped too. Not on Windows, unless the time was up.
- Without internet it works when the packages were already downloaded. Otherwise the answer says that no tests ran.

This was on Linux. Windows and macOS were not tried by hand.

## What does not work yet

- **Packages listed in other places.** Poetry's own table, `setup.py` and a list that points to another one (`-r base.txt`) are
  not read. The tests then fail on both copies with `No module named ...`.
- **Old packages on a new Python.** `flask==0.12`, for example, installs on Python 3.13 but cannot start.
- **Projects that must be installed themselves**, such as ones that ask for their own version number.
- **Tests that need a database server or a setting from `.env`.**
- **Stopping halfway.** If Paraxyte is closed or killed while tests run, those tests go on until they end by themselves, and
  folders named `paraxyte-...` stay in the temporary folder. You can delete them.
