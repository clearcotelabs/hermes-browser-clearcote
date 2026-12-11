# Docker end-to-end test

Runs the plugin inside the official `nousresearch/hermes-agent` image as the image's normal `hermes`
user: unit tests, `hermes plugins validate`/`doctor`, a real `hermes plugins install` + `enable`, and
one `browser_exec` call that loads a page in a Clearcote browser started by the plugin.

```bash
cd hermes-browser-clearcote
rm -rf tests/docker-e2e/plugin && mkdir tests/docker-e2e/plugin && git archive HEAD | tar -x -C tests/docker-e2e/plugin
docker build -t cc-hermes-test:local tests/docker-e2e
docker run --rm --user hermes --shm-size=1g cc-hermes-test:local
docker rmi cc-hermes-test:local nousresearch/hermes-agent:latest && docker builder prune -af
```

Pass: section 5 prints `PAGE {...}` and the `SESSION` line has `"clearcote": true` and no
`fallback_reason`. A `fallback_reason` means Clearcote failed and Hermes fell back to its own Chromium.

`doctor` reports the clearcote requirement as unsatisfied: it runs before the plugin is installed, when
the dependency is not in Hermes's environment yet.
