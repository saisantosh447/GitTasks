# Role: `lvm`

Production-style, **collection-free** Ansible role for provisioning a full LVM stack on RHEL-family Linux servers (`EL 8` / `EL 9`):

`PV (/dev/sdb)` → `VG (vg_data)` → `LV (lv_data, 5G)` → `Filesystem (xfs)` → `Persistent UUID /etc/fstab entry` → `Mount (/mnt/data)`

## Safety Guards

- Asserts RedHat-family OS and supported filesystem (`xfs` or `ext4`).
- Verifies target device exists and is a block device (`stat.isblk`).
- Aborts if the device already belongs to a **different** Volume Group.
- Aborts if an uninitialized device has existing signatures (`blkid`) or active mount points (`lsblk`).
- Aborts if the Logical Volume is already formatted with a **different** filesystem type.
- Uses **UUID-based** `/etc/fstab` entries (with `backup: true` and `systemctl daemon-reload` handler).
- Fully safe in `--check` mode (no mutations and no undefined variable errors).

## Variables (`defaults/main.yml`)

| Variable | Default | Description |
| :--- | :--- | :--- |
| `lvm_pv_device` | `/dev/sdb` | Raw block device for the Physical Volume. |
| `lvm_vg_name` | `vg_data` | Volume Group name. |
| `lvm_lv_name` | `lv_data` | Logical Volume name. |
| `lvm_lv_size` | `5G` | Fixed size (`5G`, `500M`) or extents (`100%FREE`). |
| `lvm_fstype` | `xfs` | Filesystem type (`xfs` or `ext4`). |
| `lvm_mount_point` | `/mnt/data` | Mount directory path. |
| `lvm_mount_options` | `defaults` | Mount options written to `/etc/fstab`. |
| `lvm_allow_wipe_signature` | `false` | Safety lock against wiping devices with existing signatures. |

## Verification on `sindhu`

```bash
lsblk
sudo pvs
sudo vgs
sudo lvs
df -hT /mnt/data
grep /mnt/data /etc/fstab
```
