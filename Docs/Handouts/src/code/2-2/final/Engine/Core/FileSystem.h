#pragma once

#include <filesystem>
#include <string>
#include <vector>

namespace FileSystem
{
    // Walks up from the folder of the executable until a folder that holds Assets/ is found.
    [[nodiscard]] bool Init();

    // Both need a successful Init().
    const std::filesystem::path& GetAssetRoot();
    std::filesystem::path        GetAssetPath( const std::filesystem::path& relative_path );

    // The whole file, byte for byte. On failure the reason is logged and the output is empty.
    [[nodiscard]] bool ReadText( const std::filesystem::path& file, std::string& out_text );
    [[nodiscard]] bool ReadBinary( const std::filesystem::path& file,
                                   std::vector<unsigned char>& out_bytes );
}
