# SPDX-License-Identifier: Apache-2.0
"""Deterministic offline checks for tesseract-ocr/tesseract at a924623e6fde8a75bbbec4c642c9eea509b231e1."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from subprocess import run
import sys

HERE = Path(__file__).resolve().parent
PINNED = {
    "include/tesseract/baseapi.h": "b831f039fc7ac887d96cd70081cc2143bca25522b433a8b4c240177f5a87c16a"
}

if len(sys.argv) > 2:
    raise SystemExit("Expected at most one local source root")
root = Path(sys.argv[1]) if len(sys.argv) == 2 else None
if root:
    for path, digest in PINNED.items():
        if sha256((root / path).read_bytes()).hexdigest() != digest:
            raise SystemExit("SDK file changed, review required for " + path)
    print("Pinned source match", len(PINNED))

with TemporaryDirectory() as tmp:
    work = Path(tmp)
    (work / "tesseract").mkdir()
    (work / "tesseract/baseapi.h").write_text("""
#pragma once
#include <cstring>
namespace tesseract {
struct TessBaseAPI {
    const char *text = nullptr;
    int reads = 0;
    int clears = 0;
    void Clear() { ++clears; }
    char *GetUTF8Text() {
        ++reads;
        if (!text) return nullptr;
        auto result = new char[std::strlen(text) + 1];
        return std::strcpy(result, text);
    }
};
}
""")
    (work / "test.cpp").write_text(r"""
#include "approved_sign.hpp"
#include <cassert>
int main() {
    tesseract::TessBaseAPI engine;
    const std::map<std::string, std::string, std::less<>> map {
        {"EXIT_1", "EXIT"}, {"INVALID", "file:/bad"}, {"file:/bad", "EXIT"}
    };
    assert(!m3_vt::approved_sign(false, engine, map));
    assert(engine.reads == 0 && engine.clears == 1);
    assert(!m3_vt::approved_sign(true, engine, map));
    engine.text = "EXIT_1\n";
    assert(m3_vt::approved_sign(true, engine, map).value() == "EXIT");
    for (auto s : {"file:/bad", "INVALID", "EXIT_1\nEXIT_2", "UNKNOWN", ""}) {
        engine.text = s;
        assert(!m3_vt::approved_sign(true, engine, map));
    }
    assert(engine.reads == 7 && engine.clears == 8);
}
""")
    run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-I", work,
         "-I", HERE, work / "test.cpp", "-o", work / "test"], check=True)
    run([work / "test"], check=True)
    print("Host checks passed")
