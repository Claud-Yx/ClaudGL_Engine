#include "pch.h"
#include "Manager/InputManager.h"

#include "Core/Assert.h"
#include "Core/EngineCore.h"

bool MInputManager::IsValidKey( EKey key )
{
    const int code = static_cast<int>( key );
    return code >= 0 && code < kKeyRangeMax;
}

void MInputManager::cbSetKey( GLFWwindow* window, int key, int, int action, int )
{
    // GLFW_KEY_UNKNOWN comes from outside: not a bug, so no assert.
    if ( !IsValidKey( static_cast<EKey>( key ) ) ) return;

    GEngine* engine = static_cast<GEngine*>( glfwGetWindowUserPointer( window ) );
    ASSERT_MSG( engine != nullptr, "the window has no user pointer" );

    engine->GetInputManager()->_current_keys[key] = ( action != GLFW_RELEASE );
}

void MInputManager::Update()
{
    _previous_keys = _current_keys;
}

bool MInputManager::IsKeyPressed( EKey key ) const
{
    ASSERT_MSG( IsValidKey( key ), "key code was {}", static_cast<int>( key ) );
    const int code = static_cast<int>( key );
    return _current_keys[code] && !_previous_keys[code];
}

bool MInputManager::IsKeyHeld( EKey key ) const
{
    ASSERT_MSG( IsValidKey( key ), "key code was {}", static_cast<int>( key ) );
    const int code = static_cast<int>( key );
    return _current_keys[code] && _previous_keys[code];
}

bool MInputManager::IsKeyReleased( EKey key ) const
{
    ASSERT_MSG( IsValidKey( key ), "key code was {}", static_cast<int>( key ) );
    const int code = static_cast<int>( key );
    return !_current_keys[code] && _previous_keys[code];
}
