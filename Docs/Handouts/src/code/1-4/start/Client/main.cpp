#include "pch.h"

#include <cstdlib>

#include "Core/EngineCore.h"
#include "Manager/InputManager.h"

void cbFramebufferSize( GLFWwindow*, int width, int height )
{
    glViewport( 0, 0, width, height );
}

void cbUpdate( float )
{
    MInputManager* input = GEngine::Get().GetInputManager();

    if ( input->IsKeyPressed( EKey::A ) ) glClearColor( 0.5f, 0.2f, 0.2f, 1.0f );
    if ( input->IsKeyPressed( EKey::S ) ) glClearColor( 0.2f, 0.5f, 0.2f, 1.0f );
    if ( input->IsKeyPressed( EKey::D ) ) glClearColor( 0.2f, 0.2f, 0.5f, 1.0f );
}

int main()
{
    GEngine&   engine = GEngine::Get();
    const auto result = engine.Init( 4, 6, 800, 600, "ClaudGL Engine", nullptr, nullptr );
    if ( result != GEngine::InitErrorCode::Success ) return EXIT_FAILURE;

    engine.SetFramebufferSizeCallback( cbFramebufferSize );
    engine.SetUpdateCallback( cbUpdate );
    engine.Run();
    return EXIT_SUCCESS;
}
