# Ansible Roles Learning & Production Guide (RHEL HTTPD Project)

A real-world DevOps guide built directly inside `Yogi4157/GitActions`, converting the standalone `playbooks/install_httpd.yml` into a reusable, multi-role Ansible architecture without modifying existing working playbooks or CI/CD workflows.

> **Environment Note:** Your existing `inventory/hosts` (`sindhu` — `192.168.1.42`) and `ansible.cfg` (`roles_path = ./roles`) are reused. On your RHEL controller, pull this repo and optionally symlink or copy into `~/playbooks`.

---

## 1. What Are Ansible Roles & Why Are They Used?

An **Ansible Role** is a standardized, reusable bundle of automation content (tasks, variables, templates, static files, handlers, metadata, and docs) organized in a predictable directory layout.

| Standalone Playbook | Ansible Role Architecture |
| :--- | :--- |
| Monolithic — mixes vars, templates, tasks, and handlers in one file. | Modular — clear separation of concerns across `defaults/`, `vars/`, `tasks/`, `handlers/`, `templates/`, `files/`, `meta/`. |
| Copy-paste needed for every new project or server group. | Reusable — call `roles: [httpd]` from any playbook or inventory. |
| Hard to override per environment (`dev` vs `prod`). | Designed for overrides via `defaults/main.yml`, `group_vars`, `host_vars`, `vars_files`, and `-e`. |
| Difficult to share dependencies across teams. | Native dependency resolution in `meta/main.yml`. |

---

## 2. Project & Role Architecture

```mermaid
flowchart LR
    Play["playbooks/site.yml (hosts: webservers)"] --> Ext["vars/httpd_external.yml"]
    Play --> Role["roles/httpd"]
    Role -->|"meta/main.yml dependency"| Common["roles/common (timezone, packages, sysctl)"]
    Role --> Install["tasks/install.yml (dnf)"]
    Role --> Config["tasks/configure.yml (template + copy)"]
    Role --> Service["service: httpd"]
    Role --> FW["tasks/firewall.yml (service_facts + firewall-cmd)"]
    Role --> Verify["tasks/verify.yml (uri HTTP 200)"]
    Config -.->|"notify"| Handlers["handlers/main.yml (httpd -t, restart httpd)"]
    FW -.->|"notify"| FWHandler["Reload firewalld"]
    Common --> Target["RHEL Hosts: webservers (sindhu 192.168.1.42)"]
    Verify --> Target
```

### Role Directory Structure (`roles/httpd/`)

| Path | Purpose |
| :--- | :--- |
| `defaults/main.yml` | Low-precedence, caller-overrideable default variables. |
| `vars/main.yml` | Higher-precedence internal constants for the role. |
| `tasks/main.yml` | Entry point — validates OS family, includes modular task files (`install.yml`, `configure.yml`, `firewall.yml`, `verify.yml`). |
| `handlers/main.yml` | Event-driven actions executed only when notified by a `changed` task (`httpd -t`, restart/reload HTTPD, reload `firewalld`). |
| `templates/` | Jinja2 `.j2` files rendered dynamically per host (`index.html.j2`, `httpd-vhost.conf.j2`). |
| `files/` | Static files copied verbatim via `ansible.builtin.copy` (`robots.txt`). |
| `meta/main.yml` | Galaxy/role metadata and dependencies (`httpd` → `common`). |
| `README.md` | Role contract — inputs, defaults, tags, and example usage. |

---

## 3. `defaults/main.yml` vs `vars/main.yml` (Variable Precedence)

Ansible applies strict precedence rules (from **lowest** to **highest** for common sources):

1. `roles/<role>/defaults/main.yml` *(lowest — designed to be overridden)*
2. Inventory `group_vars/all` → `group_vars/<group>` → `host_vars/<host>`
3. Play `vars:` and `vars_files:` *(e.g. `vars/httpd_external.yml`)*
4. `roles/<role>/vars/main.yml` *(overrides `defaults/`, inventory, and play `vars_files`!)*
5. Role parameters passed inline (`- role: httpd`, `vars: { httpd_manage_firewall: false }`)
6. Task-level `vars:` and `set_fact`
7. Extra vars (`ansible-playbook ... -e "httpd_port=8080"`) *(highest — overrides everything)*

**Rule of thumb:**
- Put **user-facing knobs** (`httpd_port`, `httpd_site_title`, `httpd_manage_firewall`) in **`defaults/main.yml`**.
- Put **internal constants** (`httpd_supported_os_families`, `httpd_webroot_owner`, `httpd_role_version`) in **`vars/main.yml`**.

---

## 4. `tasks/` vs `handlers/`

- **Tasks** run sequentially on every playbook execution in order.
- **Handlers** run **only once**, at the end of the play (or immediately when `ansible.builtin.meta: flush_handlers` runs), and **only if** at least one task with `notify:` reported `changed`.
- In `roles/httpd/handlers/main.yml`, `Validate httpd config` (`httpd -t`) is defined **before** `Restart httpd` so Apache syntax is checked before restarting the daemon!
- Handlers execute in the order defined in `handlers/main.yml`, **not** the order listed in `notify:`.

---

## 5. `templates/` vs `files/`

| Directory | Module | When to Use |
| :--- | :--- | :--- |
| `templates/` | `ansible.builtin.template` | Dynamic files containing Jinja2 variables/loops/conditionals (`index.html.j2`, `httpd-vhost.conf.j2`). |
| `files/` | `ansible.builtin.copy` | Static files copied byte-for-byte with zero rendering (`robots.txt`, certificates, archives). |

---

## 6. Role Dependencies & Multiple Roles

### Dependencies (`roles/httpd/meta/main.yml`)
```yaml
dependencies:
  - role: common
    tags:
      - common
      - dependencies
```
Running `playbooks/site.yml` automatically executes `common` before `httpd`. You can disable its tasks without editing `meta/main.yml` by passing `-e common_enabled=false`.

### Multiple Roles (`playbooks/platform_stack.yml`)
Combines all 6 roles in one orchestrated playbook with feature flags:
- `common` — Timezone (`Asia/Kolkata` via `timedatectl`), baseline packages, sysctl drop-in.
- `firewall` — Detects `firewalld.service`, idempotently manages lists of services and ports.
- `linux_users` — Creates `developers` group and `devuser01`–`devuser05` (locked password by default; optional SHA-512 hash).
- `httpd` — Apache HTTPD installation, config, template, static file, service, and URI verification (`httpd_manage_firewall: false` since `firewall` role handles it).
- `monitoring` — Prometheus Node Exporter user, systemd unit, and `/metrics` check (`-e enable_monitoring=true`).
- `docker` — Docker CE RHEL repo, Engine + Compose plugin, `daemon.json`, and service (`-e enable_docker=true`).

### Important `firewalld` Collection Note
In **Ansible Core 2.10+**, `ansible.builtin.firewalld` no longer exists — it moved to **`ansible.posix.firewalld`**. To keep this project runnable on bare `ansible-core 2.21.7` without external collections, `roles/httpd/tasks/firewall.yml` and `roles/firewall/tasks/main.yml` check `ansible.builtin.service_facts` first and execute idempotent `firewall-cmd` commands only when `firewalld.service` is running. (If you install `ansible.posix` via `ansible-galaxy collection install ansible.posix`, you can switch those tasks to `ansible.posix.firewalld`.)

---

## 7. Execution, Tags, Check Mode & Verification Commands

Run from the repository root (`GitActions/` or `~/playbooks/` on your RHEL controller):

### Validation & Inspection
```bash
yamllint .
ansible-playbook --syntax-check playbooks/site.yml
ansible-playbook --syntax-check playbooks/platform_stack.yml
ansible-lint playbooks/site.yml
ansible-playbook playbooks/site.yml --list-tasks --list-tags
```

### Dry-Run (`--check`) & Live Execution
```bash
# Dry run (verify tasks safely without making changes)
ansible-playbook playbooks/site.yml --check --diff

# Full deployment
ansible-playbook playbooks/site.yml

# Run only installation tasks
ansible-playbook playbooks/site.yml --tags install

# Run only configuration and service restart tasks
ansible-playbook playbooks/site.yml --tags "configure,service"

# Skip firewall and common dependency tasks
ansible-playbook playbooks/site.yml --skip-tags "firewall,common"

# Resume from a specific task
ansible-playbook playbooks/site.yml --start-at-task "Deploy custom HTML landing page from Jinja2 template"

# Override defaults on the fly (highest precedence)
ansible-playbook playbooks/site.yml -e "httpd_environment=staging" -e "httpd_manage_firewall=false"

# Run full platform stack with monitoring and Docker enabled
ansible-playbook playbooks/platform_stack.yml -e "enable_monitoring=true enable_docker=true"
```

### Verify HTTPD on Target Host (`sindhu` — `192.168.1.42`)
```bash
systemctl status httpd
systemctl is-enabled httpd
ss -lntp | grep ':80'
curl -i http://localhost
curl -i http://localhost/robots.txt
```

---

## 8. GitHub Actions Integration

A separate workflow was added at `.github/workflows/httpd-role-ci-cd.yml` (`HTTPD Role CI/CD`) without modifying your existing `ci-cd.yml` or `user-management.yml` workflows:
1. Checks out the repository & sets up Python 3.12.
2. Installs `ansible-core`, `ansible-lint`, and `yamllint`.
3. Runs `yamllint .`.
4. Runs `ansible-playbook --syntax-check` on `site.yml` and `platform_stack.yml`.
5. Runs `ansible-lint` on both playbooks (and transitively all roles).
6. On `main` pushes (or manual `workflow_dispatch`), triggers AWX via REST API with strict TLS (`--cacert`) using reused secrets (`AWX_URL`, `AWX_TOKEN`, `AWX_CA_CERT`) and a new separate secret `AWX_HTTPD_ROLE_JOB_TEMPLATE_ID`.

---

## 9. Troubleshooting

| Issue | Diagnostic / Fix |
| :--- | :--- |
| `ERROR! the role 'httpd' was not found` | Verify `roles_path = ./roles` exists in `ansible.cfg` and you are running `ansible-playbook` from the repo root. |
| `ansible.builtin.firewalld was not found` | In `ansible-core` 2.10+, use `ansible.posix.firewalld` (requires `ansible.posix`) or `firewall-cmd` as implemented here. |
| `firewalld is not running` | Expected safe skip! Start it only if policy requires (`sudo systemctl enable --now firewalld`). |
| `httpd -t` syntax failure in handler | Run `sudo httpd -t` and inspect `/etc/httpd/conf.d/custom-site.conf`. |
| `HTTP 200` verification fails in `--check` mode | All `ansible.builtin.uri` health checks already include `when: not ansible_check_mode`. |
| Port 80 unreachable from outside `sindhu` | Verify `ss -lntp \| grep ':80'`, `sudo firewall-cmd --list-all`, and SELinux (`getenforce`). |
| Second run reports `changed > 0` | Run with `--diff -v` to pinpoint which task changed (usually unguarded `command:` or dynamic timestamp/salt). |

---

## 10. Ansible Roles Interview Questions & Answers

1. **What is the difference between `defaults/main.yml` and `vars/main.yml`?**
   `defaults/main.yml` has the lowest precedence and is meant for variables callers routinely override (`httpd_port`, `httpd_site_title`). `vars/main.yml` has much higher precedence (even beating inventory `group_vars` and play `vars_files`) and should hold internal role constants.

2. **When do Ansible handlers run, and what happens if a task fails before the end of the play?**
   Handlers run once at the end of the play only when notified by a changed task. If an earlier task fails, notified handlers do **not** run unless `--force-handlers` is passed or `meta: flush_handlers` already executed before the failure.

3. **How do `import_role` and `include_role` differ?**
   `import_role` is **static** (parsed at playbook load time; tags and play syntax checks apply to all imported tasks automatically). `include_role` is **dynamic** (processed at runtime; supports loops and `when:` evaluated per task dynamically).

4. **Why does `ansible-playbook playbooks/site.yml` need `roles_path = ./roles` in `ansible.cfg`?**
   By default Ansible looks for roles in `playbooks/roles/` (relative to the playbook file). Setting `roles_path = ./roles` allows keeping roles at the repository root cleanly shared by all playbooks and AWX.

5. **How do you make a `command` task idempotent in Ansible?**
   Either query current state first (`changed_when: false`, `failed_when: false`, `check_mode: false`) and guard the mutating task with `when:`, or use `creates:`/`removes:` and explicit `changed_when:`.

6. **How do you prevent duplicate execution of a role dependency?**
   By default Ansible deduplicates identical role+parameter combinations within a play (`allow_duplicates: false` is the default in `meta/main.yml`).

7. **How do you verify idempotency in CI/CD?**
   Run the playbook twice against a test target (e.g., Molecule/Docker/staging VM) and assert the second run finishes with `changed=0` and `failed=0`.

8. **Why should `firewalld` be checked with `service_facts` before calling `firewall-cmd`?**
   Minimal RHEL images and containers may not have `firewalld` installed or running. Checking first prevents unhandled failures and gives operators a clear diagnostic message.
