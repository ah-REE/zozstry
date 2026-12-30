#!/bin/sh
# Tries Zozstry on one distribution, the way a new user would.
# GitHub Actions runs this as root in a fresh container: try-on-linux.sh appimage|deb|rpm
# /zozstry is the repository, with the installers that were just built.
set -eu
kind=$1
files=/zozstry/installers
. /etc/os-release
echo "=== $PRETTY_NAME, $kind"

install() {
    case "$ID ${ID_LIKE:-}" in
        *debian*) DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends "$@" ;;
        *suse*)   zypper --non-interactive --quiet install --no-recommends --allow-unsigned-rpm "$@" ;;
        *fedora*) dnf install -y -q --setopt=install_weak_deps=False "$@" ;;
        *arch*)   pacman -S --needed --noconfirm "$@" ;;
        *void*)   xbps-install -y "$@" ;;
    esac > /tmp/install.log 2>&1 || { tail -30 /tmp/install.log; exit 1; }
}

# A real system already has its package lists. These images come without them.
case "$ID ${ID_LIKE:-}" in
    *debian*) apt-get update -qq ;;
    *arch*)   pacman -Syu --noconfirm > /dev/null ;;
    *void*)   xbps-install -Syu xbps > /dev/null && xbps-install -Syu > /dev/null ;;
esac

if [ "$kind" = appimage ]; then
    cd /tmp
    cp "$files"/*.AppImage zozstry.AppImage
    chmod +x zozstry.AppImage
    ./zozstry.AppImage --appimage-extract > /dev/null
    engine=/tmp/squashfs-root/usr/bin/zozstry-core
    app="env APPIMAGE_EXTRACT_AND_RUN=1 /tmp/zozstry.AppImage"

    echo "Before: $("$engine" --check-tools restore)"
    "$engine" --install-tools
else
    install "$files"/*."$kind"
    engine=/usr/bin/zozstry-core
    app=/usr/bin/zozstry
    command -v pkexec
fi

echo "=== Every tool must be there now"
"$engine" --check-tools restore | tee /tmp/tools.json
grep -q '"missing": \[\]' /tmp/tools.json
PATH="$PATH:/usr/sbin:/sbin"
for tool in parted mkfs.vfat mkfs.ntfs; do command -v "$tool"; done
"$engine"

echo "=== The window must open"
# A desktop has these. A container doesn't.
case "$ID ${ID_LIKE:-}" in
    *debian*) install xvfb imagemagick libgtk-3-0 libegl1 libgles2 libgl1-mesa-dri fonts-dejavu-core ;;
    *suse*)   install xorg-x11-server-Xvfb ImageMagick gtk3-tools Mesa-libEGL1 Mesa-libGL1 Mesa-dri dejavu-fonts ;;
    *fedora*) install xorg-x11-server-Xvfb ImageMagick gtk3 libglvnd-gles mesa-libEGL mesa-libGL mesa-dri-drivers dejavu-sans-fonts ;;
    *arch*)   install xorg-server-xvfb imagemagick gtk3 mesa ttf-dejavu ;;
    *void*)   install bash xorg-server-xvfb ImageMagick gtk+3 mesa-dri libEGL libGL dejavu-fonts-ttf ;;
esac
Xvfb :9 -screen 0 1040x860x24 > /dev/null 2>&1 &
sleep 3
export DISPLAY=:9
$app > /tmp/app.log 2>&1 &
sleep 25
import -window root "/zozstry/window-$kind.png"
grep -v "^$" /tmp/app.log | tail -15
