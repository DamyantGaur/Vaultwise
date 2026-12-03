# Vaultwise cloud deployment

| Target | What it serves | Access |
| --- | --- | --- |
| [Live Sites demo](https://vaultwise-policy-evidence-demo.woodycivet256.chatgpt.site) | Evidence Lab with 18 fictional policies and browser-side search | Initially private to the site owner |
| GitHub Pages via Actions | Same Evidence Lab, automatically released from this repository after CI passes | Depends on the repository and Pages plan |
| Private Linux cloud VM | FastAPI dashboard, document vault, hybrid Q&A, summaries and Ollama | Through an SSH tunnel for the operator |

## Enable automatic cloud releases on GitHub

1. Push the project to a GitHub repository you control, with the default branch named `main`. Include the hidden `.github` directory.
2. In **Settings → Pages**, set **Source** to **GitHub Actions**. If Pages is unavailable for your repository or plan, choose an eligible repository. The Pages bundle is built solely from the fictional `data/corpus/` directory and four static source files. GitHub repository visibility separately controls who can see the rest of the files.
3. In **Settings → Secrets and variables → Actions → Variables**, create the repository variable `PUBLISH_EVIDENCE_LAB` with the value `true`. If you use deployment protection rules, allow `main` on the `github-pages` environment.
4. In **Actions → CI/CD**, choose **Run workflow** and select `main`, or push a new commit to `main`. The deployment job links to the Pages URL and verifies the live HTML and policy corpus. Pull requests run checks without publishing.

For a failed release, inspect the step output. For a faulty live release, revert the relevant change on `main` and let the checks publish the corrected version. The Sites demo has its own hosting release. The Actions workflow deploys to Pages. [GitHub Pages custom workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)

## Run the full application on a private cloud VM

Use an Ubuntu Linux VM in an account you control, with Docker Engine and the Compose plugin. For the bundled CPU models, 4 vCPUs, 8 GB RAM and 30 GB of disk are a starting point to benchmark. Provisioning and storage can incur charges. Set inbound SSH to your address, keep ports 8080 and 11434 off the public interface, and use an unprivileged VM operator account. [Connect to an EC2 Linux instance](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/connect-to-linux-instance.html) · [Install Docker on Ubuntu](https://docs.docker.com/engine/install/ubuntu/)

Copy the project to the VM or clone a repository you control. From the checkout, run the following. `sudo` is needed for the bind directory if the VM operator's UID differs from the app container's UID 1000.

```bash
sudo install -d -o 1000 -g 1000 -m 0700 "$HOME/.vaultwise/uploads"
docker compose config --quiet
docker compose up -d --build
docker compose ps --all
curl -fsS http://127.0.0.1:8080/health
```

The first start pulls both models. Wait for the one-off `models` container to exit successfully. `/health` should show `ollama_reachable: true`. Run a sample question to verify model generation and index initialization.

```bash
curl -fsS --max-time 300 http://127.0.0.1:8080/ask \
  -H 'Content-Type: application/json' \
  --data '{"question":"How many days of paid annual leave do employees get?","doc_ids":["hr-leave-policy"]}'
```

From the operator's computer, open an SSH tunnel and then visit `http://127.0.0.1:8080`.

```bash
ssh -N -L 8080:127.0.0.1:8080 ubuntu@YOUR_VM_HOST
```

Use `docker compose logs models ollama app` to investigate startup failures. `docker compose down` stops the application while preserving Docker volumes. The private VM workflow assumes one trusted operator. A team rollout needs application-level authentication and document-level authorization before granting shared access.
