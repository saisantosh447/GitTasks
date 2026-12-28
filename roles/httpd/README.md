# Role: `httpd`

Reusable, idempotent Ansible role that installs, configures, secures (via `firewalld` when active), starts, and verifies Apache HTTPD on RHEL-family Linux servers (`EL 8` / `EL 9`).

## Dependencies

Defined in `meta/main.yml`:
- `common` (runs automatically before `httpd` unless `common_enabled: false` is set)

## Key Variables

### Overrideable Defaults (`defaults/main.yml`)

| Variable | Default | Description |
| :--- | :--- | :--- |
| `httpd_packages` | `['httpd']` | Packages installed via `ansible.builtin.dnf`. |
| `httpd_port` | `80` | Listening port for the custom VirtualHost. |
| `httpd_server_admin` | `admin@example.local` | Apache `ServerAdmin` directive. |
| `httpd_document_root` | `/var/www/html` | Document root directory. |
| `httpd_site_title` | `"Managed by Ansible Roles"` | HTML `<title>` text. |
| `httpd_site_heading` | `"Apache HTTPD Deployed via Reusable Ansible Role"` | Page heading (also asserted in `verify.yml`). |
| `httpd_environment` | `production` | Displayed environment label. |
| `httpd_manage_firewall` | `true` | Enables conditional `firewalld` rule management. |
| `httpd_firewall_zone` | `public` | Target `firewalld` zone. |
| `httpd_firewall_service` | `http` | `firewalld` service name to allow. |
| `httpd_verify_http` | `true` | Runs `ansible.builtin.uri` health verification. |
| `httpd_deploy_robots_txt` | `true` | Deploys static `files/robots.txt` via `ansible.builtin.copy`. |

### Internal Role Constants (`vars/main.yml`)

Higher-precedence platform constants (`httpd_supported_os_families`, file owners/groups/modes, `httpd_role_version`).

## Tags

- `install` — Package installation (`tasks/install.yml`)
- `configure` — Document root, VirtualHost template, `index.html.j2`, and `robots.txt`
- `service` — Enables and starts `httpd` and flushes handlers
- `firewall` — Conditional `firewalld` detection and rule management
- `verify` — HTTP 200 and content check via `ansible.builtin.uri`
- `httpd` — Runs all HTTPD role tasks

## Firewalld Module Note

`ansible.builtin.firewalld` does **not** exist in `ansible-core` 2.10+ (it moved to `ansible.posix.firewalld`). To avoid external collection dependencies on bare `ansible-core 2.21.7`, `tasks/firewall.yml` uses `ansible.builtin.service_facts` and idempotent `firewall-cmd` commands. If you install `ansible.posix`, you can swap those two tasks to `ansible.posix.firewalld`.

## Example Usage

```yaml
- name: Deploy Apache HTTPD using reusable role
  hosts: webservers
  become: true
  roles:
    - httpd
```
