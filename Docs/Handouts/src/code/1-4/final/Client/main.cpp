#include "pch.h"

#include <cstdlib>
#include <iostream>

#include "Core/EngineCore.h"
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

const char* StageName( GEngine::InitErrorCode code )
{
    switch ( code )
    {
    case GEngine::InitErrorCode::GLFWFailed:   return "GLFW initialization";
    case GEngine::InitErrorCode::WindowFailed: return "window creation";
    case GEngine::InitErrorCode::GLADFailed:   return "OpenGL function loading";
    case GEngine::InitErrorCode::Success:      return "none";
    }
    return "?";
}

int main()
{
    GEngine&   engine = GEngine::Get();
    const auto result = engine.Init( 4, 6, 800, 600, "ClaudGL Engine", nullptr, nullptr );
    if ( result != GEngine::InitErrorCode::Success )
    {
        std::cerr << "Engine init failed: " << StageName( result ) << '\n';
        return EXIT_FAILURE;
    }

    engine.SetFramebufferSizeCallback( cbFramebufferSize );
    engine.SetUpdateCallback( cbUpdate );
    engine.Run();

    engine.Shutdown();
    return EXIT_SUCCESS;
}
