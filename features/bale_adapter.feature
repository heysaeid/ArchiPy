@unit @bale
Feature: Bale Messenger bot adapter

  Scenario Outline: Fetch the bot identity
    Given a <kind> Bale adapter with a fake token
    And the Bale API returns a bot named "test_bot"
    When I request the Bale bot identity
    Then the Bale bot username is "test_bot"
    And the Bale API received a POST to "getMe"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Send a text message with an inline keyboard
    Given a <kind> Bale adapter with a fake token
    And the Bale API acknowledges messages with id 42
    When I send "سلام" to Bale chat 7 with an inline button "تایید" carrying "confirm"
    Then the Bale message id is 42
    And the Bale request body has chat id 7 and text "سلام"
    And the Bale request body has an inline button "تایید" carrying "confirm"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Upload a document
    Given a <kind> Bale adapter with a fake token
    And the Bale API acknowledges documents with id 77
    When I send a Bale document named "report.pdf" with content "pdf-bytes" to chat 7
    Then the Bale message id is 77
    And the Bale upload contains filename "report.pdf" and content "pdf-bytes"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Poll updates that contain messages and callbacks
    Given a <kind> Bale adapter with a fake token
    And the Bale API answers "getUpdates" with JSON:
      """
      [
        {
          "update_id": 10,
          "message": {
            "message_id": 1,
            "date": 1700000000,
            "chat": {
              "id": 7,
              "type": "private"
            },
            "from": {
              "id": 5,
              "is_bot": false,
              "first_name": "Sara"
            },
            "text": "/start"
          }
        },
        {
          "update_id": 11,
          "callback_query": {
            "id": "cb1",
            "from": {
              "id": 5,
              "is_bot": false,
              "first_name": "Sara"
            },
            "data": "confirm"
          }
        }
      ]
      """
    When I poll Bale updates
    Then Bale update 0 has text "/start" from user 5
    And Bale update 1 has callback data "confirm" from user 5

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Download a file by id
    Given a <kind> Bale adapter with a fake token
    And the Bale API returns file "files/report.pdf" for "f1"
    When I download Bale file "f1"
    Then the downloaded Bale content is "file-bytes"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Set a webhook
    Given a <kind> Bale adapter with a fake token
    And the Bale API accepts webhooks
    When I set the Bale webhook to "https://bot.example.com:443/hook"
    Then the Bale call succeeds
    And the Bale request body has url "https://bot.example.com/hook"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Read full chat information
    Given a <kind> Bale adapter with a fake token
    And the Bale API returns chat 7 titled "تیم"
    When I read Bale chat 7
    Then the Bale chat title is "تیم"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Answer a callback query
    Given a <kind> Bale adapter with a fake token
    And the Bale API accepts callback answers
    When I answer Bale callback "cb1" with "ثبت شد"
    Then the Bale call succeeds
    And the Bale request body has callback "cb1" and text "ثبت شد"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Delete the webhook
    Given a <kind> Bale adapter with a fake token
    And the Bale API accepts webhook deletion
    When I delete the Bale webhook
    Then the Bale call succeeds
    And the Bale API received a POST to "deleteWebhook"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Copy a message
    Given a <kind> Bale adapter with a fake token
    And the Bale API copies messages to id 99
    When I copy Bale message 5 from chat 8 to chat 7
    Then the Bale copied message id is 99
    And the Bale request body has from chat 8 and message 5

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Show a typing status
    Given a <kind> Bale adapter with a fake token
    And the Bale API accepts chat actions
    When I show Bale typing in chat 7
    Then the Bale call succeeds
    And the Bale request body has action "typing"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Map an HTTP server failure to service unavailable
    Given a <kind> Bale adapter with a fake token
    And the Bale API fails "getMe" with HTTP 500
    When I request the Bale bot identity
    Then the Bale call fails with "ServiceUnavailableError"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario: Reject an insecure webhook URL before calling Bale
    Given I try to create a Bale webhook request for "http://bot.example.com/hook"
    Then the Bale webhook request is rejected

  Scenario: Reject an insecure API base URL
    Given I try to create a Bale config with base URL "http://tapi.bale.ai"
    Then the Bale config is rejected

  Scenario Outline: Preserve message text whitespace
    Given a <kind> Bale adapter with a fake token
    And the Bale API acknowledges messages with id 42
    When I send " hello " to Bale chat 7
    Then the Bale request body has chat id 7 and text " hello "

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario: Build a disabled inline button without an action
    Given I build a disabled Bale inline button "Sold out"
    Then the Bale disabled button has no action

  Scenario Outline: Map an invalid token to an invalid token error
    Given a <kind> Bale adapter with a fake token
    And the Bale API rejects "getMe" as unauthorized
    When I request the Bale bot identity
    Then the Bale call fails with "InvalidTokenError"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Surface the retry delay of a flood response
    Given a <kind> Bale adapter with a fake token
    And the Bale API floods "sendMessage" for 30 seconds
    When I send "hello" to Bale chat 7
    Then the Bale call fails with "RateLimitExceededError"
    And the Bale error carries retry after 30

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Surface the retry delay of a rate limit
    Given a <kind> Bale adapter with a fake token
    And the Bale API rate-limits "sendMessage" for 30 seconds
    When I send "hello" to Bale chat 7
    Then the Bale call fails with "RateLimitExceededError"
    And the Bale error carries retry after 30

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Map network failures to network errors
    Given a <kind> Bale adapter with a fake token
    And the Bale API is unreachable
    When I request the Bale bot identity
    Then the Bale call fails with "NetworkError"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Map a malformed response to a bad gateway error
    Given a <kind> Bale adapter with a fake token
    And the Bale API answers "getMe" with JSON:
      """
      {
        "id": "not-an-integer"
      }
      """
    When I request the Bale bot identity
    Then the Bale call fails with "BadGatewayError"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Replace and read the command menu
    Given a <kind> Bale adapter with a fake token
    And the Bale API accepts commands
    When I set a Bale command "start" described as "شروع"
    Then the Bale call succeeds
    And the Bale request body has command "start" described as "شروع"
    When I read Bale commands
    Then Bale command 0 is "start"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario Outline: Edit a message text
    Given a <kind> Bale adapter with a fake token
    And the Bale API acknowledges edits with message id 42
    When I edit Bale message 42 in chat 7 to "سلام دوباره"
    Then the Bale message text is "سلام دوباره"
    And the Bale request body has message 42 and text "سلام دوباره"

    Examples:
      | kind  |
      | sync  |
      | async |

  Scenario: Require a bot token
    Given a Bale adapter without a token
    Then the Bale call fails with "ConfigurationError"
