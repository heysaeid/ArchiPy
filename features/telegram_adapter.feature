@telegram @async @unit
Feature: Telegram bot adapter

  Scenario: Read the bot identity
    Given a Telegram bot API fake
    And a Telegram bot adapter
    When I fetch the bot identity
    Then the bot username is "archipy_bot"
    And the bot id is 42

  Scenario: Send a text message
    Given a Telegram bot API fake
    And a Telegram bot adapter
    When I send "Hello from ArchiPy" to chat 100 with parse mode "HTML"
    Then the message text is "Hello from ArchiPy"
    And the message was sent to chat 100
    And the Telegram API received a "sendMessage" request with "parse_mode" "HTML"

  Scenario: Edit and delete a message
    Given a Telegram bot API fake
    And a Telegram bot adapter
    When I edit message 55 in chat 100 to "Edited text"
    Then the message text is "Edited text"
    When I delete message 55 in chat 100
    Then the delete request succeeded
    And the Telegram API received a "deleteMessage" request for message 55 in chat 100

  Scenario: Send a document from disk
    Given a Telegram bot API fake
    And a Telegram bot adapter
    And a temporary Telegram document "report.txt" with content "quarterly report"
    When I send the Telegram document "report.txt" to chat 100 with caption "Report"
    Then the message caption is "Report"
    And the Telegram API received an uploaded "document" named "report.txt" with content "quarterly report"

  Scenario: Forward a message
    Given a Telegram bot API fake
    And a Telegram bot adapter
    When I forward message 77 from chat 200 to chat 100
    Then the message text is "forwarded"
    And the Telegram API received a "forwardMessage" request for message 77 in chat 100

  Scenario: Call a Bot API method through the escape hatch
    Given a Telegram bot API fake
    And a Telegram bot adapter
    When I call the Telegram method "getChat" with "chat_id" 100
    Then the raw Telegram result has chat id 100

  Scenario: Fetch updates with long polling disabled
    Given a Telegram bot API fake
    And a Telegram bot adapter
    When I request Telegram updates with offset 100 and timeout 0
    Then 2 Telegram updates are returned
    And Telegram update 100 has a message with text "Incoming"
    And Telegram update 101 has a callback query with data "yes"

  Scenario: Set and read the webhook
    Given a Telegram bot API fake
    And a Telegram bot adapter
    When I set the Telegram webhook to "https://example.com/telegram" with secret "webhook-secret"
    Then the Telegram webhook was set
    And the Telegram webhook info URL is "https://example.com/telegram"
    And the Telegram API received a "setWebhook" request with "secret_token" "webhook-secret"

  Scenario: Answer a callback query
    Given a Telegram bot API fake
    And a Telegram bot adapter
    When I answer Telegram callback query "cb-1" with text "Done"
    Then the callback answer succeeded

  Scenario: Download a file
    Given a Telegram bot API fake
    And a Telegram bot adapter
    When I download Telegram file "doc_1"
    Then the downloaded bytes are "hello file"

  Scenario: A Telegram rate limit becomes a domain error
    Given a Telegram bot API fake
    And the Telegram API will fail "sendMessage" with status 429 and retry_after 7
    And a Telegram bot adapter
    When I try to send "Hello" to chat 100
    Then a rate limit error is raised with retry_after 7

  Scenario: An invalid bot token becomes a domain error
    Given a Telegram bot API fake
    And the Telegram API will fail "getMe" with status 401
    And a Telegram bot adapter
    When I try to fetch the bot identity
    Then an invalid token error is raised

  Scenario: A missing bot token is rejected
    When I build a Telegram adapter without a bot token
    Then a Telegram configuration error is raised for "telegram"

  Scenario: An unreachable Bot API becomes a network error
    Given a Telegram bot adapter pointing at an unreachable Bot API
    When I try to fetch the bot identity
    Then a network error is raised for "Telegram"

  Scenario: A download larger than the limit is rejected
    Given a Telegram bot API fake
    And the Telegram API reports file "big_1" with size 10
    And a Telegram bot adapter
    When I try to download Telegram file "big_1" with a maximum of 4 bytes
    Then a file too large error is raised for 10 bytes

  Scenario: A streamed download larger than the limit is rejected
    Given a Telegram bot API fake
    And the Telegram API reports file "stream_1" with size 1
    And a Telegram bot adapter
    When I try to download Telegram file "stream_1" with a maximum of 4 bytes
    Then a file too large error is raised for 10 bytes

  Scenario Outline: Invalid Telegram settings are rejected
    When I build a Telegram config with <field> set to <value>
    Then the Telegram config is rejected for <field>

    Examples:
      | field             | value |
      | TIMEOUT           | 0     |
      | LONG_POLL_TIMEOUT | 51    |
      | MAX_DOWNLOAD_SIZE | 0     |
      | MAX_UPLOAD_SIZE   | 0     |
      | MAX_CONNECTIONS   | 0     |
