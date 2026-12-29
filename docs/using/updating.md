# Updating and removing

## Update

```bash
pipx upgrade paraxyte
paraxyte setup tools        # a new version may use newer scanners
```

What changed is in the [changelog](../../CHANGELOG.md).

## Remove

```bash
paraxyte setup github --disconnect      # only if you connected GitHub
pipx uninstall paraxyte
```

Your settings, reports and scanners stay in `~/.paraxyte`. Delete that folder too if you want nothing left.
