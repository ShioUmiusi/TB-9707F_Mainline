# Licenses

Kernel patch series and build tooling for the Lenovo Legion Y700 Gen1
(TB-9707F, SM8250-AC).

## Patches and project scripts

Copyright the TB-9707F contributors.

The patches in `patches/` are kernel code and are provided under the same
license as the Linux kernel they apply to: **GPL-2.0-only WITH
Linux-syscall-note** for the kernel as a whole, and each file keeps whatever
license its original header declares.

`scripts/`, `config/`, and the device tree files in `dts/` written for this
project are licensed under the **GNU General Public License, version 2 or (at
your option) any later version** (`GPL-2.0-or-later`).
License text: [GPL-2.0](https://www.gnu.org/licenses/old-licenses/gpl-2.0.txt).

## Upstream and bundled works

- The patches apply to and modify the Linux kernel, which is GPL-2.0.
- Anything derived from another project keeps that project's license; the
  commit message of the patch says where it came from. See the *Upstream
  sources* section of `README.md` for the list.

## Not in this repository

This repository carries **no firmware and no vendor binaries**. Device trees are
hardware descriptions, not redistribution of vendor code. Patches that need
firmware say so in their commit message and read it from the device at runtime.
