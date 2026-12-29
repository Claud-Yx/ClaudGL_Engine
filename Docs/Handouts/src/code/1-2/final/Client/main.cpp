#include "pch.h"

#include <cmath>
#include <cstdlib>

#include "Core/EngineCore.h"

void cbFramebufferSize( GLFWwindow*, int width, int height )
{
    glViewport( 0, 0, width, height );
}

void cbUpdate( float delta_time )
{
    static float time = 0.0f;               // seconds since the first frame; survives between calls
    time += delta_time;

    const float brightness = 0.5f + 0.5f * std::sin( glm::pi<float>() * time );    // period: 2 seconds
    glClearColor( 0.2f * brightness, 0.6f * brightness, 0.6f * brightness, 1.0f );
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
