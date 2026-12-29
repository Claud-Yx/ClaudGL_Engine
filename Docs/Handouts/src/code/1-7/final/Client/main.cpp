#include "pch.h"

#include <algorithm>
#include <cstdlib>
#include <span>

#include "Core/EngineCore.h"
#include "Core/FileSystem.h"
#include "Core/Logger.h"
#include "Manager/InputManager.h"

void cbFramebufferSize( GLFWwindow*, int width, int height )
{
    glViewport( 0, 0, width, height );
}

void cbUpdate( float )
{
    GEngine&       engine = GEngine::Get();
    MInputManager* input  = engine.GetInputManager();

    if ( input->IsKeyPressed( EKey::A ) ) glClearColor( 0.5f, 0.2f, 0.2f, 1.0f );
    if ( input->IsKeyPressed( EKey::S ) ) glClearColor( 0.2f, 0.5f, 0.2f, 1.0f );
    if ( input->IsKeyPressed( EKey::D ) ) glClearColor( 0.2f, 0.2f, 0.5f, 1.0f );
    if ( input->IsKeyPressed( EKey::Escape ) ) engine.RequestQuit();
}

std::string HexText( std::span<const unsigned char> bytes )
{
    std::string text;
    for ( const unsigned char byte : bytes )
    {
        if ( !text.empty() ) text += ' ';
        text += std::format( "{:02X}", byte );
    }
    return text;
}

// The test of lesson 1-7: one text file and one binary file, reported through the logger.
void ReportTestFiles()
{
    const std::filesystem::path text_path = FileSystem::GetAssetPath( "Text/hello.txt" );
    std::string                 text;
    if ( FileSystem::ReadText( text_path, text ) )
    {
        LOG_INFO( "File", "Text/hello.txt: {} bytes on disk, {} characters, {} lines",
                  std::filesystem::file_size( text_path ), text.size(),
                  std::count( text.begin(), text.end(), '\n' ) );
    }

    std::vector<unsigned char> bytes;
    if ( FileSystem::ReadBinary( FileSystem::GetAssetPath( "Data/ramp.bin" ), bytes ) )
    {
        bool is_ramp = ( bytes.size() == 256 );
        for ( std::size_t i = 0; i < bytes.size(); ++i )
        {
            if ( bytes[i] != i ) is_ramp = false;
        }

        const std::span<const unsigned char> all   = bytes;
        const std::size_t                    count = std::min<std::size_t>( 8, all.size() );
        LOG_INFO( "File", "Data/ramp.bin: {} bytes, first {}: {}, {}", bytes.size(), count,
                  HexText( all.first( count ) ), is_ramp ? "ramp ok" : "not a ramp" );
    }
}

int main()
{
    GLogger::Get().Init( "ClaudGL.log" );
    LOG_INFO( "File", "working directory: {}", std::filesystem::current_path().generic_string() );

    if ( !FileSystem::Init() )
    {
        GLogger::Get().Shutdown();
        return EXIT_FAILURE;        // the reason is in the log already
    }
    LOG_INFO( "File", "asset root: {}", FileSystem::GetAssetRoot().generic_string() );
    ReportTestFiles();

    GEngine&   engine = GEngine::Get();
    const auto result = engine.Init( 4, 6, 800, 600, "ClaudGL Engine", nullptr, nullptr );
    if ( result != GEngine::InitErrorCode::Success )
    {
        LOG_ERROR( "Core", "engine init failed at stage {}", static_cast<int>( result ) );
        GLogger::Get().Shutdown();
        return EXIT_FAILURE;
    }

    engine.SetFramebufferSizeCallback( cbFramebufferSize );
    engine.SetUpdateCallback( cbUpdate );
    engine.Run();

    engine.Shutdown();
    GLogger::Get().Shutdown();
    return EXIT_SUCCESS;
}
