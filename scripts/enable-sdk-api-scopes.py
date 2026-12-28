#!/usr/bin/env python3
"""Enable system/test API scopes only when their signature files exist.

Some framework SDK libraries are built without standard libs, so Soong leaves
their system/test scopes off, but the generated all-non-updatable test stubs
still refer to them. Core libraries such as libcore have no system/test API
files at all, so enabling those scopes unconditionally breaks them.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path


def main() -> int:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "build/soong/java/sdk_library.go")
    text = path.read_text(encoding="utf-8")

    forced = re.compile(
        r"func \(module \*SdkLibrary\) generateTestAndSystemScopesByDefault\(\) bool \{\n"
        r"\t// The frogger product does not set the legacy SDK-library defaults, but\n"
        r"\t// framework modules still consume the generated test API modules\.\n"
        r"\treturn true\n"
        r"\}"
    )
    text = forced.sub(
        "func (module *SdkLibrary) generateTestAndSystemScopesByDefault() bool {\n"
        "\treturn module.sdkLibraryProperties.Generate_system_and_test_apis\n"
        "}",
        text,
        count=1,
    )

    old = (
        "\thasSystemAndTestApis := sdkDep.hasStandardLibs()\n"
        "\tmodule.sdkLibraryProperties.Generate_system_and_test_apis = hasSystemAndTestApis\n"
    )
    new = (
        "\thasSystemAndTestApis := sdkDep.hasStandardLibs()\n"
        "\tif !hasSystemAndTestApis {\n"
        "\t\tapiDir := module.getApiDir()\n"
        "\t\thasSystemAndTestApis = true\n"
        "\t\tfor _, name := range []string{\"system-current.txt\", \"system-removed.txt\", \"test-current.txt\", \"test-removed.txt\"} {\n"
        "\t\t\tif !android.ExistentPathForSource(mctx, path.Join(mctx.ModuleDir(), apiDir, name)).Valid() {\n"
        "\t\t\t\thasSystemAndTestApis = false\n"
        "\t\t\t}\n"
        "\t\t}\n"
        "\t}\n"
        "\tmodule.sdkLibraryProperties.Generate_system_and_test_apis = hasSystemAndTestApis\n"
    )
    if old not in text:
        print("hasSystemAndTestApis block not found", file=sys.stderr)
        return 1
    text = text.replace(old, new, 1)

    old_any = "\tanyScopesExplicitlyEnabled := false\n"
    new_any = "\tanyScopesExplicitlyEnabled := !module.generateTestAndSystemScopesByDefault()\n"
    if old_any not in text:
        print("anyScopesExplicitlyEnabled block not found", file=sys.stderr)
        return 1
    text = text.replace(old_any, new_any, 1)

    path.write_text(text, encoding="utf-8")
    print("enabled SDK API scopes only where the api files exist")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
