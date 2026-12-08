# Spec Delta

## Purpose

Lets a user sign in to the todo-sql mobile app with their existing account, stay signed in across app restarts, and
sign out, with the access token kept where other apps cannot read it.

## ADDED Requirements

### Requirement: Sign in with email and password
The app SHALL show a sign-in screen when no valid token is stored, and SHALL sign the user in with their email and
password against the todo-sql server.

#### Scenario: Correct credentials
- **WHEN** the user submits a registered email and the right password
- **THEN** the app stores the returned token and shows the personal tasks screen

#### Scenario: Wrong credentials
- **WHEN** the server rejects the email or password
- **THEN** the app stays on the sign-in screen and shows the server's message, and nothing is stored

#### Scenario: Server unreachable
- **WHEN** the request cannot reach the server
- **THEN** the app stays on the sign-in screen and shows the address it tried

#### Scenario: Missing input
- **WHEN** the email or the password is empty
- **THEN** the app does not send a request

### Requirement: Token kept in secure storage
The app SHALL keep the access token only in the device's secure storage and SHALL send it as a bearer token on every
request after sign-in.

#### Scenario: Restart while signed in
- **WHEN** the app is closed and opened again with an unexpired token stored
- **THEN** the user lands on the personal tasks screen without signing in again

#### Scenario: Token never shown
- **WHEN** an error is displayed or logged by the app
- **THEN** it does not contain the token or the password

### Requirement: Sign out
The app SHALL let the signed-in user sign out, which removes the stored token.

#### Scenario: Sign out
- **WHEN** the user chooses Sign out
- **THEN** the stored token is removed and the sign-in screen is shown

### Requirement: Expired or rejected token
The app SHALL treat a 401 response to any request as a signed-out state.

#### Scenario: Token expired
- **GIVEN** the user is signed in and the token has expired
- **WHEN** any request returns 401
- **THEN** the stored token is removed and the sign-in screen is shown with a message that the session ended

### Requirement: Backend address from configuration
The app SHALL take the server address from the `EXPO_PUBLIC_API_URL` setting and SHALL accept plain HTTP only in
development builds.

#### Scenario: Address configured
- **WHEN** `EXPO_PUBLIC_API_URL` is set
- **THEN** every request goes to that address

#### Scenario: Release build with plain HTTP
- **GIVEN** a release build
- **WHEN** the configured address starts with `http://`
- **THEN** the app refuses to send requests and shows that an HTTPS address is required
