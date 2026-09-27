#!/bin/bash
set -e

SRCDIR="/root/kernel_m326b"
OUTDIR="$SRCDIR/out"

TOOLCHAIN_GCC="$SRCDIR/toolchain/gcc/linux-x86/aarch64/aarch64-linux-android-4.9/bin"
TOOLCHAIN_CLANG="$SRCDIR/toolchain/clang/host/linux-x86/clang-r383902/bin"

export PATH="/usr/bin:/bin:/usr/local/bin:$TOOLCHAIN_CLANG:$TOOLCHAIN_GCC"

export CROSS_COMPILE="aarch64-linux-android-"
export CC="clang"
export CLANG_TRIPLE="aarch64-linux-gnu-"
export ARCH="arm64"
export ANDROID_MAJOR_VERSION="r"

export KCFLAGS="-w"
export CONFIG_SECTION_MISMATCH_WARN_ONLY="y"

echo "=== Building Kernel for Samsung Galaxy M32 5G (SM-M326B) ==="
echo "Source: $SRCDIR"
echo "Output: $OUTDIR"

# Step 1: Config
if [ ! -f "$OUTDIR/.config" ]; then
    echo "[*] Generating defconfig (a32xu_defconfig)..."
    make -C "$SRCDIR" O="$OUTDIR" a32xu_defconfig
    "$SRCDIR/scripts/config" --file "$OUTDIR/.config" --enable CONFIG_SYSVIPC
    "$SRCDIR/scripts/config" --file "$OUTDIR/.config" --enable CONFIG_POSIX_MQUEUE
    "$SRCDIR/scripts/config" --file "$OUTDIR/.config" --enable CONFIG_IPC_NS
    make -C "$SRCDIR" O="$OUTDIR" olddefconfig
fi

# Step 2: Verify in .config
echo "=== Verifying .config options ==="
grep -E 'CONFIG_(SYSVIPC|POSIX_MQUEUE|IPC_NS)=' "$OUTDIR/.config"

# Step 3: Build Image.gz
NPROC=$(nproc)
echo "[*] Compiling Image.gz with $NPROC threads..."
make -C "$SRCDIR" O="$OUTDIR" -j"$NPROC" Image.gz

if [ -f "$OUTDIR/arch/arm64/boot/Image.gz" ]; then
    echo "[✓] Kernel compiled successfully: $OUTDIR/arch/arm64/boot/Image.gz"
    ls -lh "$OUTDIR/arch/arm64/boot/Image.gz"
else
    echo "[✗] Error: Image.gz not found!"
    exit 1
fi
