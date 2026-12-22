"""
PlatformIO post script: completes the SDK library rebuild that enables TLS 1.3.

With custom_sdkconfig set, the platform rebuilds the Arduino SDK libraries but
only copies the archives at the top level of each component. The Mbed TLS
archives are nested deeper, so the prebuilt ones without TLS 1.3 would stay in
use, with headers that no longer match them.

This script copies the nested archives as they are built, and stops the build
if the library that is about to be linked has no TLS 1.3 code.
"""
import shutil
from pathlib import Path

Import("env")  # noqa: F821  (SCons injection)

# Path below $BUILD_DIR/esp-idf -> name used by the Arduino SDK libraries.
ARCHIVES = {
    "mbedtls/mbedtls/library/libmbedtls.a": "libmbedtls_2.a",
    "mbedtls/mbedtls/library/libmbedcrypto.a": "libmbedcrypto.a",
    "mbedtls/mbedtls/library/libmbedx509.a": "libmbedx509.a",
    "mbedtls/mbedtls/3rdparty/everest/libeverest.a": "libeverest.a",
    "mbedtls/mbedtls/3rdparty/p256-m/libp256m.a": "libp256m.a",
}
TLS13_SYMBOL = b"mbedtls_ssl_tls13_handshake_client_step"


def lib_dir():
    package = env.PioPlatform().get_package_dir("framework-arduinoespressif32-libs")  # noqa: F821
    return Path(package) / env.BoardConfig().get("build.mcu") / "lib"  # noqa: F821


def copy_archive(target, source, env):  # noqa: ARG001
    for node in target:
        path = Path(node.get_abspath())
        for nested, name in ARCHIVES.items():
            if path.as_posix().endswith("/esp-idf/" + nested):
                shutil.copyfile(path, lib_dir() / name)
                print(f"tls13_libs: installed {name}")


def check_tls13(target, source, env):  # noqa: ARG001
    if TLS13_SYMBOL not in (lib_dir() / "libmbedtls_2.a").read_bytes():
        print("tls13_libs: ERROR: the SDK libraries have no TLS 1.3 support.")
        print("tls13_libs: delete firmware/sdkconfig.defaults and build again.")
        return 1
    return 0


for nested in ARCHIVES:
    env.AddPostAction("$BUILD_DIR/esp-idf/" + nested, copy_archive)  # noqa: F821
env.AddPreAction("$BUILD_DIR/${PROGNAME}.elf", check_tls13)  # noqa: F821
