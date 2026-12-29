#include "pch.h"

#include <cstdlib>

#include "Core/EngineCore.h"

int main()
{
    GEngine&   engine = GEngine::Get();
    const auto result = engine.Init( 4, 6, 800, 600, "ClaudGL Engine", nullptr, nullptr );
    if ( result != GEngine::InitErrorCode::Success ) return EXIT_FAILURE;

    // Temporary: lesson 1-2 moves this loop into the engine.
    GLFWwindow* window = engine.GetMainWindow();
    while ( !glfwWindowShouldClose( window ) )
    {
        glfwPollEvents();
        glClear( GL_COLOR_BUFFER_BIT );
        glfwSwapBuffers( window );
    }
    return EXIT_SUCCESS;
}
