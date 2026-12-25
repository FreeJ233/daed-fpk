#!/bin/bash
# 本地构建脚本（Linux / macOS / WSL）；Windows 可直接用 GitHub Actions。
# 用法:
#   DAED_VERSION=v2.1.1 ./scripts/build-fpk.sh arm64
#   DAED_VERSION=v2.1.1 ./scripts/build-fpk.sh x86_64
set -euo pipefail

ARCH="${1:-arm64}"
DAED_VERSION="${DAED_VERSION:-v2.1.1}"
PKG_VERSION="${DAED_VERSION#v}"

case "${ARCH}" in
    arm64)  PLATFORM=arm ;;
    x86_64) PLATFORM=x86 ;;
    *) echo "Unsupported arch: ${ARCH} (use arm64 or x86_64)" >&2; exit 1 ;;
esac

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "${WORK}"' EXIT

cd "${WORK}"
echo "==> Downloading daed ${DAED_VERSION} (${ARCH})"
curl -fsSL -o daed.deb \
    "https://github.com/daeuniverse/daed/releases/download/${DAED_VERSION}/installer-daed-linux-${ARCH}.deb"
dpkg-deb -x daed.deb rootfs

echo "==> Staging FPK project"
mkdir -p fpk
cp -r "${ROOT}/fpk/." fpk/
mkdir -p fpk/app/bin fpk/app/share fpk/app/ui/images
install -Dm755 rootfs/usr/bin/daed fpk/app/bin/daed
cp rootfs/usr/share/daed/geoip.dat fpk/app/share/geoip.dat
cp rootfs/usr/share/daed/geosite.dat fpk/app/share/geosite.dat
cp rootfs/usr/share/icons/hicolor/64x64/apps/daed.png fpk/app/ui/images/icon_64.png
cp rootfs/usr/share/icons/hicolor/256x256/apps/daed.png fpk/app/ui/images/icon_256.png
cp rootfs/usr/share/icons/hicolor/256x256/apps/daed.png fpk/ICON.PNG
cp rootfs/usr/share/icons/hicolor/256x256/apps/daed.png fpk/ICON_256.PNG

sed -i -E "s/^version[[:space:]]*=.*/version = ${PKG_VERSION}/" fpk/manifest
sed -i -E "s/^platform[[:space:]]*=.*/platform = ${PLATFORM}/" fpk/manifest

echo "==> Downloading fnpack"
if [ -n "${FNPACK_KEY:-}" ] && [ -n "${FNPACK_CERT:-}" ]; then
    curl -fsSL -o fnpack https://static2.fnnas.com/fnpack/fnpack-1.3.4-linux-amd64
    chmod +x fnpack
    SIGN_ARGS=(--key "${FNPACK_KEY}" --cert "${FNPACK_CERT}")
else
    curl -fsSL -o fnpack https://static2.fnnas.com/fnpack/fnpack-1.2.3-linux-amd64
    chmod +x fnpack
    SIGN_ARGS=()
fi

echo "==> Building FPK"
./fnpack build -d fpk "${SIGN_ARGS[@]}"
FPK_NAME="daed-${PLATFORM}-${PKG_VERSION}.fpk"
mv fpk/daed.fpk "${ROOT}/${FPK_NAME}"
sha256sum "${ROOT}/${FPK_NAME}" > "${ROOT}/${FPK_NAME}.sha256"
echo "==> Done: ${ROOT}/${FPK_NAME}"
