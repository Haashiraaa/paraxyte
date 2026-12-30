# What Paraxyte asks a server from the inside. It only reads: no line here may write, install or restart anything.
# It never reads what is in a .env file, a key or a password. `mark` is a word that nobody could guess, set before this.
export LC_ALL=C PATH="$PATH:/usr/sbin:/sbin"
cd /

look() {
    part=$1; shift
    printf '\n%s %s\n' "$mark" "$part"
    "$@" 2>/dev/null </dev/null
    printf '\n%s = %s\n' "$mark" "$?"
}

accounts() { getent passwd | awk -F: '$7 !~ /(nologin|false|sync|shutdown|halt)$/ {print $1}' | head -n 30; }

ssh_rules() {
    command -v sshd >/dev/null || return 127
    for name in $(accounts); do
        echo "account $name"
        sshd -T -C "user=$name,host=outside.invalid,addr=203.0.113.1" || return 1
    done
}

passwords() { for name in $(accounts); do passwd -S "$name"; done; }

keys() {
    for name in $(accounts); do
        file="$(getent passwd "$name" | cut -d: -f6)/.ssh/authorized_keys"
        [ -r "$file" ] && echo "$name $(grep -cE '^[^#]' "$file")"
    done
    return 0
}

free_sudo() { cat /etc/sudoers /etc/sudoers.d/* | grep -E '^[^#]*NOPASSWD'; return 0; }

old_firewall() {
    [ -s /proc/net/ip_tables_names ] || ! command -v nft >/dev/null || return 0
    iptables -S INPUT
}

support() { . /etc/os-release; cat "/usr/share/distro-info/$ID.csv"; }

asked_for_updates() { stat -c %Y /var/lib/apt/periodic/update-success-stamp /var/lib/apt/lists; return 0; }

can_be_reached() {
    folder=$(dirname "$1")
    while :; do
        case "$(stat -c %A "$folder")" in *x|*t) ;; *) return 1 ;; esac
        [ "$folder" = / ] && return 0
        folder=$(dirname "$folder")
    done
}

open_files() {
    find /home /root /srv /opt /var/www /var/lib/docker/volumes -maxdepth 6 -name node_modules -prune -o \
        -type f -name '.env*' -perm -004 -print | head -n 50 | while read -r file; do
        can_be_reached "$file" && echo "$file"
    done
    return 0
}

ask_postgres() {
    command -v psql >/dev/null && id postgres >/dev/null || return 127
    if [ "$(id -u)" = 0 ]; then runuser -u postgres -- psql -X -w -At -F '|' -c "$1"; else return 1; fi
}

look user id -u
look system cat /etc/os-release
look time date +%s
look people getent passwd
look groups getent group
look accounts accounts
look ssh ssh_rules
look passwords passwords
look keys keys
look free-sudo free_sudo
look guards systemctl is-active fail2ban sshguard crowdsec
look ufw ufw status verbose
look nft nft list ruleset
look iptables old_firewall
look ipv6 ip -6 -o addr show scope global
look ports ss -Htlnp
look programs ps -eo pid=,user:32=,comm=
look updates apt list --upgradable
look updates-asked asked_for_updates
look updates-settings apt-config dump
look updates-program sh -c 'command -v unattended-upgrade'
look updates-timer systemctl is-enabled apt-daily-upgrade.timer
look support support
look restart ls /var/run/reboot-required
look open-files open_files
look postgres-rules ask_postgres "SELECT type, coalesce(address, ''), auth_method FROM pg_hba_file_rules WHERE error IS NULL"
look postgres-admins ask_postgres "SELECT rolname FROM pg_roles WHERE rolsuper AND rolcanlogin AND rolname <> 'postgres'"
printf '\n%s end\n' "$mark"
