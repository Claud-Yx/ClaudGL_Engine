#include "pch.h"

#include <cstdlib>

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

int main()
{
    GLogger::Get().Init( "ClaudGL.log" );

    if ( !FileSystem::Init() )
    {
        GLogger::Get().Shutdown();
        return EXIT_FAILURE;        // the reason is in the log already
    }
    LOG_INFO( "File", "asset root: {}", FileSystem::GetAssetRoot().generic_string() );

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
