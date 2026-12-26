@api @python
Feature: Authorization Code flow with PKCE
  A client reads a user's notes without ever seeing the user's password.

  Scenario: A signed-in user's notes are returned
    Given a user who has signed in through the client
    When the client asks for the user's notes
    Then the notes are returned

  Scenario: A code cannot be exchanged with the wrong verifier
    Given an authorization code issued to the client
    When the code is exchanged with a different verifier
    Then the exchange is rejected with error "invalid_grant"

  Scenario: A code cannot be used twice
    Given an authorization code that has already been exchanged
    When the code is exchanged again
    Then the exchange is rejected with error "invalid_grant"

  Scenario: A callback the client did not start is rejected
    Given a user who has not started signing in
    When a callback arrives with an unknown state
    Then the sign-in is rejected

  Scenario: A token without the notes scope is refused
    Given an access token without the scope "notes:read"
    When the notes are requested with that token
    Then the request is refused as forbidden
