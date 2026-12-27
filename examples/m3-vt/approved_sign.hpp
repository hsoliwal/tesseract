// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <tesseract/baseapi.h>
#include <map>
#include <memory>
#include <optional>
#include <string>
#include <string_view>

namespace m3_vt {
inline bool code(std::string_view text) {
    return !text.empty() && text.size() <= 48 &&
        text.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-") == std::string_view::npos;
}

/** Consumes one dedicated, preloaded sign crop. Always clear its recognition state. */
inline std::optional<std::string> approved_sign(bool authorized, tesseract::TessBaseAPI& api,
        const std::map<std::string, std::string, std::less<>>& aliases) {
    struct Reset {
        tesseract::TessBaseAPI& engine;
        ~Reset() { engine.Clear(); }
    } reset{api};
    if (!authorized) return std::nullopt;
    const std::unique_ptr<char[]> output(api.GetUTF8Text());
    if (!output) return std::nullopt;
    std::size_t n = 0;
    while (n < 50 && output[n]) ++n;
    if (n == 50) return std::nullopt;
    std::string_view alias(output.get(), n);
    if (!alias.empty() && alias.back() == '\n') alias.remove_suffix(1);
    if (!code(alias)) return std::nullopt;
    const auto found = aliases.find(alias);
    if (found == aliases.end() || !code(found->second)) return std::nullopt;
    return found->second;
}
} // namespace m3_vt
