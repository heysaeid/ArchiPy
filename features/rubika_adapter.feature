@unit @rubika
Feature: Rubika Bot API adapter

  Scenario Outline: Read the bot profile
    Given a <kind> Rubika adapter
    And the Rubika "getMe" endpoint answers 200 with JSON:
      """
      {
        "status": "OK",
        "data": {
          "bot_id": "b1",
          "bot_title": "Demo Bot",
          "username": "demo_bot",
          "avatar": {
            "file_id": "f1"
          },
          "share_url": "https://rubika.ir/demo_bot"
        }
      }
      """
    When I read the Rubika bot profile
    Then the Rubika bot id is "b1" and username is "demo_bot"
    And the Rubika bot avatar is "f1"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Send a text message
    Given a <kind> Rubika adapter
    And the Rubika "sendMessage" endpoint answers 200 with JSON:
      """
      {
        "status": "OK",
        "data": {
          "message_id": "m1"
        }
      }
      """
    When I send Rubika message " hello " to chat "u1"
    Then the Rubika result message id is "m1"
    And the last Rubika request was to method "sendMessage"
    And the last Rubika request JSON field "chat_id" is "u1"
    And the last Rubika request JSON field "text" is " hello "
    And the last Rubika request JSON field "disable_notification" is "false"
    And the last Rubika request has no field "inline_keypad"
    And the last Rubika request has no field "reply_to_message_id"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Send a message with an inline keypad and formatting
    Given a <kind> Rubika adapter
    And the Rubika "sendMessage" endpoint answers 200 with JSON:
      """
      {
        "status": "OK",
        "data": {
          "message_id": "m2"
        }
      }
      """
    When I send a Rubika keypad message to chat "u1"
    Then the Rubika result message id is "m2"
    And the last Rubika request JSON field "inline_keypad.rows.0.buttons.0.button_text" is "OK"
    And the last Rubika request JSON field "inline_keypad.rows.0.buttons.0.type" is "Simple"
    And the last Rubika request JSON field "metadata.meta_data_parts.0.type" is "Bold"
    And the last Rubika request JSON field "metadata.meta_data_parts.0.length" is "4"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Every documented operation reaches its API method
    Given a <kind> Rubika adapter
    When I exercise every Rubika operation
    Then the Rubika calls targeted these methods:
      | method             |
      | getChat            |
      | sendPoll           |
      | sendLocation       |
      | sendContact        |
      | forwardMessage     |
      | editMessageText    |
      | editMessageKeypad  |
      | deleteMessage      |
      | setCommands        |
      | updateBotEndpoints |
      | getFile            |
      | sendFile           |
      | banChatMember      |
      | unbanChatMember    |

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Fetch updates and keep the next offset
    Given a <kind> Rubika adapter
    And the Rubika "getUpdates" endpoint answers 200 with JSON:
      """
      {
        "status": "OK",
        "data": {
          "updates": [
            {
              "type": "NewMessage",
              "chat_id": "u1",
              "new_message": {
                "message_id": "m1",
                "text": "hello",
                "time": "1700000000",
                "sender_type": "User",
                "sender_id": "u1"
              }
            },
            {
              "type": "StartedBot",
              "chat_id": "u2"
            }
          ],
          "next_offset_id": "offset-9"
        }
      }
      """
    When I fetch Rubika updates after offset "offset-8"
    Then the Rubika update batch has 2 updates and next offset "offset-9"
    And the first Rubika update has type "NewMessage" and text "hello"
    And the first Rubika update has timestamp 1700000000

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: An API error envelope becomes a failed precondition
    Given a <kind> Rubika adapter
    And the Rubika "sendMessage" endpoint answers 200 with JSON:
      """
      {
        "status": "Error",
        "error_code": "INVALID_CHAT",
        "error_message": "chat not found"
      }
      """
    When I send Rubika message "hello" to chat "u404"
    Then the Rubika call fails with "FailedPreconditionError"
    And the Rubika failure carries error code "INVALID_CHAT"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: HTTP failures are mapped to ArchiPy errors
    Given a <kind> Rubika adapter
    And the Rubika "getMe" endpoint answers <http_status> with raw body "nope"
    When I read the Rubika bot profile
    Then the Rubika call fails with "<error>"
    And the Rubika failure carries status code <http_status>

    Examples:
      | kind  | http_status | error                   |
      | sync  | 400         | InvalidArgumentError    |
      | async | 401         | InvalidTokenError       |
      | sync  | 403         | PermissionDeniedError   |
      | async | 404         | NotFoundError           |
      | sync  | 429         | RateLimitExceededError  |
      | async | 500         | ServiceUnavailableError |
      | sync  | 503         | ServiceUnavailableError |

  Scenario Outline: Malformed replies become bad gateway errors
    Given a <kind> Rubika adapter
    And the Rubika "getMe" endpoint answers 200 with raw body "<body>"
    When I read the Rubika bot profile
    Then the Rubika call fails with "BadGatewayError"

    Examples:
      | kind  | body            |
      | sync  | not json        |
      | async | not json        |
      | sync  | []              |
      | async | {"status":"OK"} |

  Scenario Outline: A send reply without a message id becomes a bad gateway error
    Given a <kind> Rubika adapter
    And the Rubika "sendMessage" endpoint answers 200 with JSON:
      """
      {
        "status": "OK",
        "data": {}
      }
      """
    When I send Rubika message "hello" to chat "u1"
    Then the Rubika call fails with "BadGatewayError"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Network failures are mapped to transport errors
    Given a <kind> Rubika adapter
    And the Rubika "getMe" endpoint fails with a <failure>
    When I read the Rubika bot profile
    Then the Rubika call fails with "<error>"
    And the Rubika failure carries service "Rubika Bot API"

    Examples:
      | kind  | failure          | error                  |
      | sync  | connection error | NetworkError           |
      | async | timeout          | ConnectionTimeoutError |

  Scenario Outline: The adapter refuses to start without a token
    When I create a <kind> Rubika adapter without a token
    Then the Rubika call fails with "ConfigurationError"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: The configured base URL and token build the request URL
    Given a <kind> Rubika adapter with token "secret-token" and base URL "https://botapi.test/v3"
    And the Rubika "getMe" endpoint answers 200 with JSON:
      """
      {
        "status": "OK",
        "data": {
          "bot_id": "b1"
        }
      }
      """
    When I read the Rubika bot profile
    Then the last Rubika request URL is "https://botapi.test/v3/secret-token/getMe"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: The adapter takes its token from global config
    Given the global Rubika token is "global-token"
    And the Rubika "getMe" endpoint answers 200 with JSON:
      """
      {
        "status": "OK",
        "data": {
          "bot_id": "b1"
        }
      }
      """
    When I create a <kind> Rubika adapter from global config
    And I read the Rubika bot profile
    Then the last Rubika request URL is "https://botapi.rubika.ir/v3/global-token/getMe"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Debug logs never contain the bot token
    Given a <kind> Rubika adapter with token "secret-token" and base URL "https://botapi.test/v3"
    And Rubika debug logging is captured
    And the Rubika "getMe" endpoint answers 200 with JSON:
      """
      {
        "status": "OK",
        "data": {
          "bot_id": "b1"
        }
      }
      """
    When I read the Rubika bot profile
    Then the Rubika debug logs mention method "getMe" but not "secret-token"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Upload a file in two steps
    Given a <kind> Rubika adapter
    And the Rubika "requestSendFile" endpoint answers 200 with JSON:
      """
      {
        "status": "OK",
        "data": {
          "upload_url": "https://upload.test/file"
        }
      }
      """
    And the Rubika "upload" endpoint answers 200 with JSON:
      """
      {
        "status": "OK",
        "data": {
          "file_id": "f9"
        }
      }
      """
    When I upload Rubika file "note.txt" with content "abc" as type "File"
    Then the Rubika result file id is "f9"
    And the first Rubika request was to method "requestSendFile"
    And the first Rubika request JSON field "type" is "File"
    And the Rubika upload sent filename "note.txt" with content "abc"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: A new chat keypad requires its payload
    Given a <kind> Rubika adapter
    When I set a new Rubika chat keypad without a keypad on chat "u1"
    Then the Rubika call fails with "InvalidArgumentError"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Remove the chat keypad without a payload
    Given a <kind> Rubika adapter
    And the Rubika "editChatKeypad" endpoint answers 200 with JSON:
      """
      {
        "status": "OK",
        "data": {}
      }
      """
    When I remove the Rubika chat keypad on chat "u1"
    Then the last Rubika request was to method "editChatKeypad"
    And the last Rubika request JSON field "chat_keypad_type" is "Remove"
    And the last Rubika request has no field "chat_keypad"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Parse a receiveUpdate webhook body
    Given a <kind> Rubika adapter
    When I parse a Rubika update webhook body:
      """
      {
        "update": {
          "type": "NewMessage",
          "chat_id": "u1",
          "new_message": {
            "message_id": "m1",
            "text": "/start",
            "sender_type": "User",
            "sender_id": "u1",
            "aux_data": {
              "start_id": "s1",
              "button_id": "b1"
            }
          }
        }
      }
      """
    Then the parsed Rubika update has type "NewMessage" and button "b1"
    And the parsed Rubika update start id is "s1"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Parse a receiveInlineMessage webhook body
    Given a <kind> Rubika adapter
    When I parse a Rubika inline-message webhook body:
      """
      {
        "inline_message": {
          "sender_id": "u1",
          "text": "clicked",
          "chat_id": "u1",
          "message_id": "m1",
          "aux_data": {
            "button_id": "accept"
          }
        }
      }
      """
    Then the parsed Rubika inline message has button "accept" in chat "u1"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: An invalid webhook body is rejected
    Given a <kind> Rubika adapter
    When I parse a Rubika update webhook body:
      """
      {
        "unexpected": {}
      }
      """
    Then the Rubika call fails with "InvalidArgumentError"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: HTTP timeout and proxy settings reach the client
    Given a <kind> Rubika adapter with a 12 second timeout and proxy "socks5://proxy.test:1080"
    Then the Rubika HTTP client times out after 12 seconds and uses proxy "socks5://proxy.test:1080"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Closing the adapter closes the HTTP client
    Given a <kind> Rubika adapter
    When I close the Rubika adapter
    Then the Rubika HTTP client is closed

    Examples:
      | kind  |
      | sync  |
      | async |
