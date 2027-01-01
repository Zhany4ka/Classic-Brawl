from Packets.Messages.Client.Alliance.Alliance_Chat_Message import AllianceChatMessage


class Chat_Message(AllianceChatMessage):
    """Legacy name for the registered club chat handler.

    The old copy could not be imported (it referenced a missing Out_Of_Sync_Message
    module) and called Addmsg without a club id. Keeping the class as an alias
    avoids two diverging implementations.
    """
