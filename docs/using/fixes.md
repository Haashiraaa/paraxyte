# Trying fixes

Claude can try a fix with Paraxyte before you use it. Paraxyte copies your project twice, changes one
copy, then scans both and runs your project's own tests on both. Your project itself is not changed.

## Without Docker

You need Claude [connected](claude.md). Then choose where the tests run:

```bash
paraxyte setup sandbox computer     # on this computer, no Docker needed
paraxyte setup sandbox docker       # in Docker, the default
paraxyte setup sandbox              # says which one is used now
```

Ask Claude: "Fix this in my shop project, and test it with Paraxyte."

## What is different without Docker

| | On this computer | In Docker |
|---|---|---|
| The tests can reach your files | yes | no |
| The tests can use the internet | yes | no |
| Python version | the one Paraxyte runs on | 3.12, or the one you choose |
| Limit on memory | none | 2 GB |

On this computer, the tests don't get the keys set in your terminal or the project's `.env`. But they can
still open your files, so **only do this with projects you trust**.

## What the answer means

| Answer | What happened |
|---|---|
| It works | the problem is gone, nothing new was found, and the tests pass |
| This change breaks something | the tests passed before it, and fail after it |
| They already failed before this change | the tests say nothing about this fix |
| No tests ran | there are none, or the project's packages could not be installed |
| Causes a new problem | a scanner found something that was not there before, however small |
| Does not solve any problem | the scanners still find the same problems |

"It works" is only as good as your tests. If none of them uses the changed code, nobody checked it.

## What it needs

Measured without Docker, on Linux with 4 processor cores, except the last line. The first time includes the download.

| Project | First time | After that | Memory | Disk |
|---|---|---|---|---|
| a small Flask app | 9 s | 4 s | 0.5 GB | 24 MB |
| a small FastAPI app | 12 s | 7 s | 0.5 GB | 34 MB |
| a small Django app | 8 s | 5 s | 0.5 GB | 62 MB |
| haashi, 239 tests | 22 s | 13 s | 0.7 GB | 115 MB |
| miharu, 290 tests | 55 s | 50 s | not measured | 145 MB |
| miharu, on a Windows PC with Arch in WSL | 161 s | 88 s | not measured | 192 MB |

Most of the memory goes to the scanners, not to the tests. The scanners take another 236 MB of disk, once.

## What does not work yet

- Packages from Poetry's own table, `setup.py`, or a list inside another list (`-r base.txt`). The tests
  then fail on both copies with `No module named ...`.
- Tests that need a database server, or a value from `.env`.
- Projects that must be installed themselves, such as ones that ask for their own version number.
- Very old packages on a new Python. `flask==0.12` installs on Python 3.13, but does not start.

## Good to know

- Packages are downloaded once, to `~/.paraxyte/tests`, and then also work without internet. Old ones are not
  removed. You can delete the folder when no fix is being tried.
- Tests that hang are stopped after `scan_timeout`: 300 seconds for each copy, unless you change it.
- If you close Paraxyte halfway, the tests go on until they end by themselves, and folders named
  `paraxyte-...` stay in the temporary folder. You can delete them.
- It was tried on Linux, and on Arch Linux in WSL. Windows itself and macOS were not tried by hand.
