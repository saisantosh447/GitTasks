# GitActions: Automated Linux Infrastructure with Ansible, GitHub Actions & AWX

This repository hosts two independent Ansible CI/CD automation pipelines targeting RHEL-family Linux servers (`sindhu` — `192.168.1.42`), orchestrated through **GitHub Actions** and **AWX** (`https://awx.alclabs.in`):

1. **HTTPD Web Server Deployment** (existing — preserved untouched): installs and configures Apache HTTPD (`playbooks/install_httpd.yml` via `.github/workflows/ci-cd.yml`).
2. **Linux User Management Automation** (new): provisions the `developers` group and 5 locked developer accounts (`playbooks/create_users.yml` + `vars/users.yml` via `.github/workflows/user-management.yml`).

---

## Architecture Diagram

```mermaid
flowchart LR
    Dev["Developer Push or PR (main)"] --> GH["GitHub Repository (Yogi4157/GitActions)"]

    subgraph GHA["GitHub Actions Runners"]
        direction TB
        HTTPD_CI["HTTPD Ansible CI-CD (ci-cd.yml)"]
        USER_CI["Linux User Management CI/CD (user-management.yml)"]
        VAL["Validate Stage: yamllint, syntax-check, ansible-lint"]
        DEPLOY["Deploy Stage: Main branch only, curl --cacert"]
        USER_CI --> VAL --> DEPLOY
    end

    GH --> HTTPD_CI
    GH --> USER_CI

    subgraph AWX["AWX Server (https://awx.alclabs.in)"]
        direction TB
        HTTPD_JT["Existing HTTPD Job Template (AWX_JOB_TEMPLATE_ID)"]
        PROJ["Project: Alpha-UserManagement"]
        USER_JT["Job Template: Alpha-Create-Linux-Users (AWX_USER_MGMT_JOB_TEMPLATE_ID)"]
        EE["Execution Env: yuva-custom-EE"]
        INV["Inventory: Linux-Storage-Targets"]
        CRED["Existing SSH Machine Credential + Privilege Escalation"]
        PROJ --> USER_JT
        EE --> USER_JT
        INV --> USER_JT
        CRED --> USER_JT
    end

    HTTPD_CI -->|"POST /api/v2/job_templates/{id}/launch/"| HTTPD_JT
    DEPLOY -->|"POST /api/v2/job_templates/{id}/launch/"| USER_JT

    USER_JT -->|"SSH + become: true"| HOST["RHEL Host: sindhu (192.168.1.42)"]
    HTTPD_JT -->|"SSH + become: true"| HOST

    HOST --> RESULT["Group: developers | Users: devuser01-devuser05 | /home/devuser* (0750) | Locked passwords"]
```

---

## Repository Structure

```text
GitActions/
├── .github/
│   └── workflows/
│       ├── ci-cd.yml               # Existing HTTPD CI/CD workflow (unchanged)
│       └── user-management.yml     # New Linux User Management CI/CD workflow
├── inventory/
│   └── hosts                       # Static inventory defining target host sindhu (192.168.1.42)
├── playbooks/
│   ├── install_httpd.yml           # Existing HTTPD playbook (unchanged)
│   └── create_users.yml            # New idempotent user management playbook
├── vars/
│   └── users.yml                   # Group, shell, home dir mode, and 5 developer usernames
├── ansible.cfg                     # Ansible defaults (inventory, host key checking, retries)
├── .yamllint                       # YAML lint rules (relaxed + document-start + max 160 chars)
├── .ansible-lint                   # Ansible Lint profile configuration (basic)
└── README.md                       # Documentation for both automation pipelines
```

---

## Configuration File Explanations

| File | Purpose |
| :--- | :--- |
| `vars/users.yml` | Centralizes user management variables (`dev_group: developers`, `dev_default_shell: /bin/bash`, `dev_home_dir_base: /home`, `dev_home_dir_mode: '0750'`, and the exact 5 entries in `dev_users`: `devuser01`–`devuser05`). |
| `playbooks/create_users.yml` | Idempotent Ansible playbook targeting `sindhu` with `become: true`. Verifies the host is RedHat-family, verifies exactly 5 users are defined, creates the `developers` group (`ansible.builtin.group`), creates all 5 users with `/bin/bash`, home directories, primary group `developers`, and locked passwords (`ansible.builtin.user` with `password_lock: true`), and enforces `0750` ownership/permissions on each home directory (`ansible.builtin.file`). |
| `.github/workflows/user-management.yml` | Separate workflow named `Linux User Management CI/CD`. Runs on pushes/PRs touching user-management files (plus manual `workflow_dispatch`). Validates with `yamllint`, `ansible-playbook --syntax-check`, and `ansible-lint`, then triggers the AWX Job Template via REST API with strict TLS (`--cacert`) only on `main`. |
| `.github/workflows/ci-cd.yml` | Existing `HTTPD Ansible CI-CD` workflow. Left untouched so HTTPD automation continues working uninterrupted. |
| `playbooks/install_httpd.yml` | Existing Apache HTTPD installation playbook for RHEL host `sindhu`. Left untouched. |
| `inventory/hosts` | Local Ansible inventory mapping `sindhu` to `192.168.1.42` with `ansible_user=ansible` and `ansible_become=true`. Used by local syntax/dry runs; AWX uses the `Linux-Storage-Targets` inventory. |
| `ansible.cfg` | Sets default inventory (`./inventory/hosts`), disables SSH host key checking for automated runs, and disables `.retry` file clutter. |
| `.yamllint` | Extends `relaxed`, enforces `document-start: enable` (`---`), and warns on lines longer than 160 characters. |
| `.ansible-lint` | Uses `profile: basic` to enforce core Ansible syntax and best-practice rules across CI/CD. |

---

## Project 1: Existing HTTPD Ansible CI/CD (Preserved)

- **Objective:** Automate Apache HTTPD installation and static page deployment on RHEL.
- **Playbook:** `playbooks/install_httpd.yml`
- **Workflow:** `.github/workflows/ci-cd.yml` (`HTTPD Ansible CI-CD`)
- **AWX Secret:** `AWX_JOB_TEMPLATE_ID` (preserved)
- **Target Host:** `sindhu` (`192.168.1.42`) in `inventory/hosts` (legacy README previously referenced `192.168.1.31`).

---

## Project 2: Linux User Management Automation

### Managed Resources

- **Primary Group:** `developers`
- **Default Shell:** `/bin/bash`
- **Home Directory Base & Mode:** `/home/<username>` (`0750`, owned by `<username>:developers`)
- **Password Policy:** Locked initially (`password_lock: true`, no plaintext passwords stored anywhere)
- **Users (exact list in `vars/users.yml`):**
  1. `devuser01`
  2. `devuser02`
  3. `devuser03`
  4. `devuser04`
  5. `devuser05`

---

## AWX Configuration Instructions

Create a new Project and Job Template in AWX (`https://awx.alclabs.in`) while reusing your existing inventory, execution environment, and SSH machine credential.

### Option A: Configure via AWX Web UI

#### 1. Create Project: `Alpha-UserManagement`

1. Log in to **AWX** → **Resources** → **Projects** → **Add**.
2. Fill in:
   - **Name:** `Alpha-UserManagement`
   - **Organization:** *(same organization as your existing HTTPD project)*
   - **Source Control Type:** `Git`
   - **Source Control URL:** `https://github.com/Yogi4157/GitActions.git`
   - **Source Control Branch/Tag/Commit:** `main`
   - **Source Control Credential:** *(only if repository is private; reuse existing GitHub credential)*
   - **Options:** Check **Update Revision on Launch** (recommended so AWX always pulls the latest `main` commit before running).
3. Click **Save** and wait for the project sync to report **Successful**.

#### 2. Create Job Template: `Alpha-Create-Linux-Users`

1. Go to **Resources** → **Templates** → **Add** → **Add job template**.
2. Fill in:
   - **Name:** `Alpha-Create-Linux-Users`
   - **Job Type:** `Run`
   - **Inventory:** `Linux-Storage-Targets` *(existing)*
   - **Project:** `Alpha-UserManagement`
   - **Execution Environment:** `yuva-custom-EE` *(existing)*
   - **Playbook:** `playbooks/create_users.yml`
   - **Credentials:** *(select your existing SSH Machine Credential)*
   - **Options:** Check **Privilege Escalation** (`become: true`).
3. Click **Save**.
4. Note the **Job Template ID** from the browser URL:
   `https://awx.alclabs.in/#/templates/job_template/<ID>/details`

### Option B: Inspect Existing IDs & Create via AWX REST API

Replace `<CA_CERT_PATH>` with your local AWX CA certificate file and ensure `AWX_TOKEN` is exported in your shell:

```bash
# 1. Look up existing Organization, Inventory, Execution Environment, and Credential IDs
curl --fail --silent --show-error --cacert <CA_CERT_PATH> \
  -H "Authorization: Bearer ${AWX_TOKEN}" \
  "https://awx.alclabs.in/api/v2/inventories/?name=Linux-Storage-Targets" | jq '.results[] | {id, name, organization}'

curl --fail --silent --show-error --cacert <CA_CERT_PATH> \
  -H "Authorization: Bearer ${AWX_TOKEN}" \
  "https://awx.alclabs.in/api/v2/execution_environments/?name=yuva-custom-EE" | jq '.results[] | {id, name, image}'

curl --fail --silent --show-error --cacert <CA_CERT_PATH> \
  -H "Authorization: Bearer ${AWX_TOKEN}" \
  "https://awx.alclabs.in/api/v2/credentials/" | jq '.results[] | {id, name, credential_type}'

# 2. Create the Project (substitute <ORG_ID>)
curl --fail --silent --show-error --cacert <CA_CERT_PATH> \
  -X POST \
  -H "Authorization: Bearer ${AWX_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Alpha-UserManagement",
    "organization": <ORG_ID>,
    "scm_type": "git",
    "scm_url": "https://github.com/Yogi4157/GitActions.git",
    "scm_branch": "main",
    "scm_update_on_launch": true
  }' \
  "https://awx.alclabs.in/api/v2/projects/" | jq '{id, name, status}'

# 3. Create the Job Template (substitute <PROJECT_ID>, <INVENTORY_ID>, <EE_ID>)
curl --fail --silent --show-error --cacert <CA_CERT_PATH> \
  -X POST \
  -H "Authorization: Bearer ${AWX_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Alpha-Create-Linux-Users",
    "job_type": "run",
    "project": <PROJECT_ID>,
    "inventory": <INVENTORY_ID>,
    "execution_environment": <EE_ID>,
    "playbook": "playbooks/create_users.yml",
    "become_enabled": true
  }' \
  "https://awx.alclabs.in/api/v2/job_templates/" | jq '{id, name}'

# 4. Attach the existing SSH Machine Credential (substitute <JT_ID> and <SSH_CRED_ID>)
curl --fail --silent --show-error --cacert <CA_CERT_PATH> \
  -X POST \
  -H "Authorization: Bearer ${AWX_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"id": <SSH_CRED_ID>}' \
  "https://awx.alclabs.in/api/v2/job_templates/<JT_ID>/credentials/"
```

---

## GitHub Secrets Configuration

Go to **Repository → Settings → Secrets and variables → Actions**:

| Secret Name | Status | Description |
| :--- | :--- | :--- |
| `AWX_URL` | Reused | Base URL of the AWX server (`https://awx.alclabs.in`). |
| `AWX_TOKEN` | Reused | AWX OAuth2 / Personal Access Token with permission to launch templates. |
| `AWX_CA_CERT` | Reused | PEM-encoded CA certificate used with `curl --cacert` for strict TLS verification. |
| `AWX_JOB_TEMPLATE_ID` | Reused (HTTPD) | Existing Job Template ID used only by `.github/workflows/ci-cd.yml`. |
| `AWX_USER_MGMT_JOB_TEMPLATE_ID` | **New (Required)** | Numeric Job Template ID of `Alpha-Create-Linux-Users`. |

Set the new secret using the GitHub CLI:

```bash
gh secret set AWX_USER_MGMT_JOB_TEMPLATE_ID --repo Yogi4157/GitActions --body "<JOB_TEMPLATE_ID>"
```

---

## Local Validation & Execution Commands

Run these from the repository root before pushing:

```bash
# YAML Lint
yamllint .

# Ansible Syntax Check
ansible-playbook --syntax-check playbooks/create_users.yml

# Ansible Lint
ansible-lint playbooks/create_users.yml

# Optional dry-run against sindhu (check mode + diff)
ansible-playbook playbooks/create_users.yml --check --diff

# Optional manual launch via AWX REST API
curl --fail --silent --show-error \
  --cacert <CA_CERT_PATH> \
  --request POST \
  --header "Authorization: Bearer ${AWX_TOKEN}" \
  --header "Content-Type: application/json" \
  "https://awx.alclabs.in/api/v2/job_templates/<JOB_TEMPLATE_ID>/launch/" | jq '{job, status}'
```

---

## Post-Deployment Verification

Run these commands on `sindhu` (`192.168.1.42`) after the AWX job completes successfully:

### Verify User Accounts

```bash
getent passwd devuser01
getent passwd devuser02
getent passwd devuser03
getent passwd devuser04
getent passwd devuser05
```

### Verify Group Membership

```bash
getent group developers
```

### Verify Home Directories and Permissions

```bash
ls -ld /home/devuser*
```

Expected permissions: `drwxr-x---` (`0750`) owned by `<user>:developers`.

### Verify User Account Information

```bash
id devuser01
id devuser02
id devuser03
id devuser04
id devuser05
```

### Verify Passwords Are Locked

```bash
for u in devuser01 devuser02 devuser03 devuser04 devuser05; do
  sudo passwd -S "$u"
done
```

Expected status flag: `L` / `LK` (locked password).

---

## Troubleshooting

### 1. AWX API / TLS / Authentication Failures

```bash
# Verify certificate chain and TLS handshake with strict CA verification
openssl s_client -connect awx.alclabs.in:443 -CAfile <CA_CERT_PATH> </dev/null

# Confirm AWX API health and reachability
curl -v --cacert <CA_CERT_PATH> "https://awx.alclabs.in/api/v2/ping/"

# Verify token permissions and Job Template ID
curl --cacert <CA_CERT_PATH> \
  -H "Authorization: Bearer ${AWX_TOKEN}" \
  "https://awx.alclabs.in/api/v2/job_templates/<JOB_TEMPLATE_ID>/" | jq '{id, name, playbook, inventory, execution_environment}'
```

- **HTTP 401/403:** Regenerate `AWX_TOKEN` or grant the token's user Execute permission on `Alpha-Create-Linux-Users`.
- **HTTP 404:** Verify `AWX_USER_MGMT_JOB_TEMPLATE_ID` matches the numeric ID of `Alpha-Create-Linux-Users`.
- **HTTP 502/503:** Check AWX reverse proxy / Kubernetes ingress / web container health on the AWX host.
- **SSL certificate error (curl exit code 60):** Ensure `AWX_CA_CERT` contains the full PEM chain (including trailing newline and `-----BEGIN CERTIFICATE-----` / `-----END CERTIFICATE-----` markers).

### 2. GitHub Actions Validation Failures

```bash
# Reproduce exact CI checks locally
yamllint -f colored .
ansible-playbook --syntax-check playbooks/create_users.yml
ansible-lint -v playbooks/create_users.yml
```

- Ensure every YAML file starts with `---` (`document-start: enable`).
- Keep lines under 160 characters to avoid `line-length` warnings.

### 3. Ansible / SSH / Privilege Escalation Failures on `sindhu`

```bash
# Test SSH connectivity and inventory resolution
ansible sindhu -m ansible.builtin.ping

# Verify OS family facts and sudo access
ansible sindhu -b -m ansible.builtin.setup -a 'filter=ansible_os_family'

# Re-run playbook with verbose output to diagnose task errors
ansible-playbook -vvv playbooks/create_users.yml
```

- If `sindhu` is missing in AWX job logs: confirm the host name inside the `Linux-Storage-Targets` inventory is exactly `sindhu`.
- If `password_lock` or `user` fails: confirm `become: true` and passwordless sudo (or sudo password credential) are enabled on the AWX SSH machine credential and `Privilege Escalation` is checked on the Job Template.

### 4. Idempotency Check

Re-run the `Alpha-Create-Linux-Users` Job Template a second time. Every task should report `ok` with `changed=0` and `failed=0`.
