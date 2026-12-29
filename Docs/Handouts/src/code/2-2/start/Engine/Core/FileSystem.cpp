#include "pch.h"
#include "Core/FileSystem.h"

#include <fstream>
#include <system_error>

#include "Core/Assert.h"
#include "Core/Logger.h"

#ifndef NOMINMAX
#define NOMINMAX         // keeps std::min and std::max usable
#endif
#undef APIENTRY         // glad.h defined it, Windows.h defines it again
#include <Windows.h>

namespace fs = std::filesystem;

namespace
{
    fs::path g_asset_root;      // empty until Init() succeeds

    fs::path ExecutablePath()
    {
        std::wstring buffer( 32768, L'\0' );     // the longest path Windows can give
        const DWORD  size   = static_cast<DWORD>( buffer.size() );
        const DWORD  length = GetModuleFileNameW( nullptr, buffer.data(), size );
        if ( length == 0 || length == size ) return {};

        buffer.resize( length );
        return buffer;
    }

    std::string LogText( const fs::path& path )
    {
        std::error_code ec;
        const fs::path  full = fs::absolute( path, ec );
        return ( ec ? path : full ).generic_string();
    }

    // Shared by both readers. Container is std::string or std::vector<unsigned char>.
    template<class Container>
    bool ReadWhole( const fs::path& file, Container& out )
    {
        out.clear();

        std::error_code      ec;
        const std::uintmax_t size = fs::file_size( file, ec );
        if ( ec )
        {
            LOG_ERROR( "File", "cannot read {} (error {})", LogText( file ), ec.value() );
            return false;
        }

        std::ifstream stream( file, std::ios::binary );
        if ( !stream.is_open() )
        {
            LOG_ERROR( "File", "cannot open {}", LogText( file ) );
            return false;
        }

        out.resize( static_cast<std::size_t>( size ) );
        stream.read( reinterpret_cast<char*>( out.data() ), static_cast<std::streamsize>( size ) );
        if ( stream.gcount() != static_cast<std::streamsize>( size ) )
        {
            LOG_ERROR( "File", "read {} of {} bytes from {}", stream.gcount(), size, LogText( file ) );
            out.clear();
            return false;
        }
        return true;
    }
}

bool FileSystem::Init()
{
    const fs::path executable = ExecutablePath();
    if ( executable.empty() )
    {
        LOG_ERROR( "File", "cannot get the path of the executable (error {})", GetLastError() );
        return false;
    }

    fs::path folder = executable.parent_path();
    while ( true )
    {
        std::error_code ec;
        if ( fs::is_directory( folder / "Assets", ec ) )
        {
            g_asset_root = folder / "Assets";
            return true;
        }

        const fs::path parent = folder.parent_path();
        if ( parent == folder ) break;           // the parent of a root is the root itself
        folder = parent;
    }

    LOG_ERROR( "File", "no Assets folder in {} or above it", LogText( executable.parent_path() ) );
    return false;
}

const fs::path& FileSystem::GetAssetRoot()
{
    ASSERT_MSG( !g_asset_root.empty(), "GetAssetRoot() needs a successful FileSystem::Init()" );
    return g_asset_root;
}

fs::path FileSystem::GetAssetPath( const fs::path& relative_path )
{
    ASSERT_MSG( !relative_path.has_root_path(), "not relative: {}", relative_path.generic_string() );
    return GetAssetRoot() / relative_path;
}

bool FileSystem::ReadText( const fs::path& file, std::string& out_text )
{
    return ReadWhole( file, out_text );
}

bool FileSystem::ReadBinary( const fs::path& file, std::vector<unsigned char>& out_bytes )
{
    return ReadWhole( file, out_bytes );
}
