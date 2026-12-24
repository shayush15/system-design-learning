# Chat Application — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class ChatService {
        +create_group(name, member_ids) Conversation
        +send_message(sender_id, conv_id, text) ChatMessage
        +mark_delivered(conv_id, msg_id, user_id)
        +mark_read(conv_id, msg_id, user_id)
        +set_online(user_id, bool)
    }
    class ChatMessage {
        +str msg_id
        +int seq
        +ReceiptStatus status
    }
    ChatService o-- ChatMessage : stores
```

## 2. Runnable Code Layout (`26.chat-application/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_chat.py`](src/test_chat.py)
