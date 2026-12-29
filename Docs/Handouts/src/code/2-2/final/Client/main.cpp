#include "pch.h"

#include <cstdlib>

#include "Core/EngineCore.h"
#include "Core/FileSystem.h"
#include "Core/Logger.h"
#include "Manager/InputManager.h"

namespace
{
    // One vertex per row: position (x, y, z), then color (r, g, b).
    const float kTriangle[] = {
        -0.5f, -0.5f, 0.0f,   1.0f, 0.0f, 0.0f,
         0.5f, -0.5f, 0.0f,   0.0f, 1.0f, 0.0f,
         0.0f,  0.5f, 0.0f,   0.0f, 0.0f, 1.0f,
    };

    const char* const kVertexSource = R"(#version 460 core
layout (location = 0) in vec3 aPos;
layout (location = 1) in vec3 aColor;
out vec3 vColor;

void main()
{
    gl_Position = vec4( aPos, 1.0 );
    vColor      = aColor;
}
)";

    const char* const kFragmentSource = R"(#version 460 core
in vec3 vColor;
out vec4 FragColor;

void main()
{
    FragColor = vec4( vColor, 1.0 );
}
)";

    GLuint g_triangle_vao{};
    GLuint g_triangle_vbo{};
    GLuint g_program{};

    const char* GLDebugSourceName( GLenum source )
    {
        switch ( source )
        {
        case GL_DEBUG_SOURCE_API:             return "API";
        case GL_DEBUG_SOURCE_WINDOW_SYSTEM:   return "Window system";
        case GL_DEBUG_SOURCE_SHADER_COMPILER: return "Shader compiler";
        case GL_DEBUG_SOURCE_THIRD_PARTY:     return "Third party";
        case GL_DEBUG_SOURCE_APPLICATION:     return "Application";
        case GL_DEBUG_SOURCE_OTHER:           return "Other";
        }
        return "?";
    }

    const char* GLDebugTypeName( GLenum type )
    {
        switch ( type )
        {
        case GL_DEBUG_TYPE_ERROR:               return "Error";
        case GL_DEBUG_TYPE_DEPRECATED_BEHAVIOR: return "Deprecated";
        case GL_DEBUG_TYPE_UNDEFINED_BEHAVIOR:  return "Undefined";
        case GL_DEBUG_TYPE_PORTABILITY:         return "Portability";
        case GL_DEBUG_TYPE_PERFORMANCE:         return "Performance";
        case GL_DEBUG_TYPE_MARKER:              return "Marker";
        case GL_DEBUG_TYPE_PUSH_GROUP:          return "Push group";
        case GL_DEBUG_TYPE_POP_GROUP:           return "Pop group";
        case GL_DEBUG_TYPE_OTHER:               return "Other";
        }
        return "?";
    }

    const char* GLDebugSeverityName( GLenum severity )
    {
        switch ( severity )
        {
        case GL_DEBUG_SEVERITY_HIGH:         return "High";
        case GL_DEBUG_SEVERITY_MEDIUM:       return "Medium";
        case GL_DEBUG_SEVERITY_LOW:          return "Low";
        case GL_DEBUG_SEVERITY_NOTIFICATION: return "Notification";
        }
        return "?";
    }

    // Looks at the severity only.
    ELogLevel GLDebugLogLevel( GLenum severity )
    {
        switch ( severity )
        {
        case GL_DEBUG_SEVERITY_HIGH:         return ELogLevel::Error;
        case GL_DEBUG_SEVERITY_MEDIUM:       return ELogLevel::Warning;
        case GL_DEBUG_SEVERITY_LOW:          return ELogLevel::Info;
        case GL_DEBUG_SEVERITY_NOTIFICATION: return ELogLevel::Trace;   // hidden: main sets Debug
        }
        return ELogLevel::Warning;
    }

    void APIENTRY cbGLDebugMessage( GLenum source, GLenum type, GLuint id, GLenum severity,
                                    GLsizei, const GLchar* message, const void* )
    {
        GLogger::Get().Log( GLDebugLogLevel( severity ), "GL", __FILE__, __LINE__,
                            std::format( "{} / {} / {} / #{}: {}", GLDebugSourceName( source ),
                                         GLDebugTypeName( type ), GLDebugSeverityName( severity ),
                                         id, message ) );
    }

    const char* GLText( GLenum name )
    {
        const GLubyte* text = glGetString( name );
        return text ? reinterpret_cast<const char*>( text ) : "(none)";
    }

    void LogDriverInfo()
    {
        LOG_INFO( "GL", "Vendor: {}", GLText( GL_VENDOR ) );
        LOG_INFO( "GL", "Renderer: {}", GLText( GL_RENDERER ) );
        LOG_INFO( "GL", "Version: {}", GLText( GL_VERSION ) );
        LOG_INFO( "GL", "GLSL: {}", GLText( GL_SHADING_LANGUAGE_VERSION ) );
    }

    void EnableDebugOutput()
    {
        GLint flags = 0;
        glGetIntegerv( GL_CONTEXT_FLAGS, &flags );
        const bool is_debug = ( flags & GL_CONTEXT_FLAG_DEBUG_BIT ) != 0;

        glEnable( GL_DEBUG_OUTPUT );
        glEnable( GL_DEBUG_OUTPUT_SYNCHRONOUS );
        glDebugMessageCallback( cbGLDebugMessage, nullptr );

        LOG_INFO( "GL", "Debug context: {}, synchronous output: {}", is_debug ? "yes" : "no",
                  glIsEnabled( GL_DEBUG_OUTPUT_SYNCHRONOUS ) ? "on" : "off" );
    }

    // Returns 0 when the shader does not compile. The info log is logged here.
    GLuint CompileShader( GLenum type, const char* source )
    {
        const GLuint shader = glCreateShader( type );
        glShaderSource( shader, 1, &source, nullptr );
        glCompileShader( shader );

        GLint is_compiled = GL_FALSE;
        glGetShaderiv( shader, GL_COMPILE_STATUS, &is_compiled );
        if ( is_compiled ) return shader;

        char info_log[1024]{};
        glGetShaderInfoLog( shader, sizeof( info_log ), nullptr, info_log );
        LOG_ERROR( "GL", "{} shader failed to compile:\n{}",
                   type == GL_VERTEX_SHADER ? "Vertex" : "Fragment", info_log );
        glDeleteShader( shader );
        return 0;
    }

    // Returns 0 when the link fails. The two shaders are left to the caller.
    GLuint LinkProgram( GLuint vertex_shader, GLuint fragment_shader )
    {
        const GLuint program = glCreateProgram();
        glAttachShader( program, vertex_shader );
        glAttachShader( program, fragment_shader );
        glLinkProgram( program );

        GLint is_linked = GL_FALSE;
        glGetProgramiv( program, GL_LINK_STATUS, &is_linked );
        if ( is_linked )
        {
            glDetachShader( program, vertex_shader );
            glDetachShader( program, fragment_shader );
            return program;
        }

        char info_log[1024]{};
        glGetProgramInfoLog( program, sizeof( info_log ), nullptr, info_log );
        LOG_ERROR( "GL", "Shader program failed to link:\n{}", info_log );
        glDeleteProgram( program );
        return 0;
    }

    bool CreateProgram()
    {
        const GLuint vertex_shader   = CompileShader( GL_VERTEX_SHADER, kVertexSource );
        const GLuint fragment_shader = CompileShader( GL_FRAGMENT_SHADER, kFragmentSource );
        if ( vertex_shader && fragment_shader )
        {
            g_program = LinkProgram( vertex_shader, fragment_shader );
        }

        glDeleteShader( vertex_shader );        // 0 is ignored
        glDeleteShader( fragment_shader );
        if ( g_program ) LOG_INFO( "GL", "Shader program linked (vertex + fragment)" );
        return g_program != 0;
    }

    void CreateTriangle()
    {
        glGenVertexArrays( 1, &g_triangle_vao );
        glGenBuffers( 1, &g_triangle_vbo );

        glBindVertexArray( g_triangle_vao );
        glBindBuffer( GL_ARRAY_BUFFER, g_triangle_vbo );
        glBufferData( GL_ARRAY_BUFFER, sizeof( kTriangle ), kTriangle, GL_STATIC_DRAW );

        const GLsizei stride       = 6 * sizeof( float );
        const void*   color_offset = reinterpret_cast<const void*>( 3 * sizeof( float ) );
        glVertexAttribPointer( 0, 3, GL_FLOAT, GL_FALSE, stride, nullptr );
        glEnableVertexAttribArray( 0 );
        glVertexAttribPointer( 1, 3, GL_FLOAT, GL_FALSE, stride, color_offset );
        glEnableVertexAttribArray( 1 );

        glBindBuffer( GL_ARRAY_BUFFER, 0 );
        glBindVertexArray( 0 );
    }

    void DeleteTriangle()
    {
        glDeleteVertexArrays( 1, &g_triangle_vao );
        glDeleteBuffers( 1, &g_triangle_vbo );
        glDeleteProgram( g_program );
    }
}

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

    glUseProgram( g_program );
    glBindVertexArray( g_triangle_vao );
    glDrawArrays( GL_TRIANGLES, 0, 3 );
}

int main()
{
    GLogger::Get().Init( "ClaudGL.log" );
    GLogger::Get().SetMinLevel( ELogLevel::Debug );     // Trace shows the GL notifications too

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

    LogDriverInfo();
    EnableDebugOutput();

    if ( !CreateProgram() )
    {
        engine.Shutdown();
        GLogger::Get().Shutdown();
        return EXIT_FAILURE;
    }
    CreateTriangle();

    engine.SetFramebufferSizeCallback( cbFramebufferSize );
    engine.SetUpdateCallback( cbUpdate );
    engine.Run();

    DeleteTriangle();           // the context is still alive here
    engine.Shutdown();
    GLogger::Get().Shutdown();
    return EXIT_SUCCESS;
}
