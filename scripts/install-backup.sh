#!/bin/sh
set -eu
cd /opt/stylemate
install -d -m 0700 /var/backups/stylemate
install -m 0644 scripts/stylemate-backup.service scripts/stylemate-backup.timer /etc/systemd/system/
systemctl daemon-reload
systemctl start stylemate-backup.service
journalctl -u stylemate-backup.service -n 6 --no-pager
systemctl enable --now stylemate-backup.timer
systemctl list-timers --all stylemate-backup.timer --no-pager
