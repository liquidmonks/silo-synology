# Contributing to `silo-synology`

Contributions improving Synology DSM 7.2+ compatibility, hardware transcoding rules, or packaging scripts are welcome.

## Before Opening a Pull Request

1. **Open or reference an issue first** for non-trivial changes so we can align on DSM confinement constraints.
2. **Verify all 7 lifecycle gates locally**:
   ```bash
   SILO_SPK_VERSION=0.1.0-2 SILO_SPK_ARCH=x86_64 ./build-spk.sh
   ./verify-mock-dsm.sh ./dist/silo-0.1.0-2-x86_64.spk
   ```
3. **Unprivileged DSM 7 requirement**: Never introduce `run-as: "root"` or `sudo` into `conf/privilege` or `scripts/*`.
4. **AI-assisted contributions**: Permitted when you have personally run `./verify-mock-dsm.sh`, reviewed every diff line, and included empirical test output in your pull request description.
