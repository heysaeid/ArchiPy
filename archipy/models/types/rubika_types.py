"""Enumerations for the Rubika Bot API."""

from enum import StrEnum


class RubikaChatType(StrEnum):
    """Type of a Rubika chat."""

    USER = "User"
    BOT = "Bot"
    GROUP = "Group"
    CHANNEL = "Channel"


class RubikaFileType(StrEnum):
    """File categories accepted by ``requestSendFile``."""

    FILE = "File"
    IMAGE = "Image"
    VOICE = "Voice"
    VIDEO = "Video"
    MUSIC = "Music"
    GIF = "Gif"


class RubikaForwardedFromType(StrEnum):
    """Source of a forwarded message."""

    USER = "User"
    CHANNEL = "Channel"
    BOT = "Bot"


class RubikaPollStatus(StrEnum):
    """Lifecycle state of a poll."""

    OPEN = "Open"
    CLOSED = "Closed"


class RubikaButtonType(StrEnum):
    """Behaviour of a Rubika keypad button."""

    SIMPLE = "Simple"
    SELECTION = "Selection"
    CALENDAR = "Calendar"
    NUMBER_PICKER = "NumberPicker"
    STRING_PICKER = "StringPicker"
    LOCATION = "Location"
    CAMERA_IMAGE = "CameraImage"
    CAMERA_VIDEO = "CameraVideo"
    GALLERY_IMAGE = "GalleryImage"
    GALLERY_VIDEO = "GalleryVideo"
    FILE = "File"
    AUDIO = "Audio"
    RECORD_AUDIO = "RecordAudio"
    TEXTBOX = "Textbox"
    LINK = "Link"
    ASK_MY_PHONE_NUMBER = "AskMyPhoneNumber"
    ASK_MY_LOCATION = "AskMyLocation"
    BARCODE = "Barcode"


class RubikaButtonSelectionType(StrEnum):
    """Presentation of a selection item."""

    TEXT_ONLY = "TextOnly"
    TEXT_IMAGE_THUMBNAIL = "TextImgThu"
    TEXT_IMAGE_BIG = "TextImgBig"


class RubikaButtonSelectionSearch(StrEnum):
    """Search mode of a selection button."""

    NONE = "None"
    LOCAL = "Local"
    API = "Api"


class RubikaButtonSelectionGet(StrEnum):
    """Item retrieval mode of a selection button."""

    LOCAL = "Local"
    API = "Api"


class RubikaButtonCalendarType(StrEnum):
    """Calendar system of a calendar button."""

    PERSIAN = "DatePersian"
    GREGORIAN = "DateGregorian"


class RubikaButtonTextboxKeypadType(StrEnum):
    """Accepted input of a textbox button."""

    STRING = "String"
    NUMBER = "Number"


class RubikaButtonTextboxLineType(StrEnum):
    """Line layout of a textbox button."""

    SINGLE_LINE = "SingleLine"
    MULTI_LINE = "MultiLine"


class RubikaButtonLocationType(StrEnum):
    """Interaction mode of a location button."""

    PICKER = "Picker"
    VIEW = "View"


class RubikaMessageSenderType(StrEnum):
    """Kind of message sender."""

    USER = "User"
    BOT = "Bot"


class RubikaUpdateType(StrEnum):
    """Kind of update delivered by polling or a webhook."""

    UPDATED_MESSAGE = "UpdatedMessage"
    NEW_MESSAGE = "NewMessage"
    REMOVED_MESSAGE = "RemovedMessage"
    STARTED_BOT = "StartedBot"
    STOPPED_BOT = "StoppedBot"
    EVENT_DATA = "EventData"


class RubikaChatKeypadType(StrEnum):
    """Set, replace, or remove the chat keypad."""

    NONE = "None"
    NEW = "New"
    REMOVE = "Remove"


class RubikaEndpointType(StrEnum):
    """Webhook endpoint kinds accepted by ``updateBotEndpoints``."""

    RECEIVE_UPDATE = "ReceiveUpdate"
    RECEIVE_INLINE_MESSAGE = "ReceiveInlineMessage"
    RECEIVE_QUERY = "ReceiveQuery"
    GET_SELECTION_ITEM = "GetSelectionItem"
    SEARCH_SELECTION_ITEMS = "SearchSelectionItems"


class RubikaMetadataType(StrEnum):
    """Inline formatting applied to a message span."""

    BOLD = "Bold"
    ITALIC = "Italic"
    MONO = "Mono"
    UNDERLINE = "Underline"
    STRIKE = "Strike"
    SPOILER = "Spoiler"
    LINK = "Link"
    MENTION_TEXT = "MentionText"
    PRE = "Pre"
    QUOTE = "Quote"


class RubikaChatAccess(StrEnum):
    """Permissions a bot can hold in a group or channel."""

    SEND_MESSAGES = "SendMessages"
    EDIT_MY_MESSAGES = "EditMyMessages"
    EDIT_ALL_MESSAGES = "EditAllMessages"
    DELETE_GLOBAL_ALL_MESSAGES = "DeleteGlobalAllMessages"
    VIEW_MEMBERS = "ViewMembers"
    BAN_MEMBER = "BanMember"


class RubikaEventType(StrEnum):
    """Membership event reported for a group or channel."""

    BOT_JOINED = "BotJoined"
    BOT_REMOVED = "BotRemoved"
    BOT_PERMISSIONS_CHANGED = "BotPermissionsChanged"


class RubikaEventJoinType(StrEnum):
    """Role with which the bot joined a chat."""

    MEMBER = "Member"
    ADMIN = "Admin"
