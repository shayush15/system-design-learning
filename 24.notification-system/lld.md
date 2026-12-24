# Notification System — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class NotificationService {
        -dict~ChannelType, NotificationChannel~ _channels
        -list~NotificationMessage~ _dlq
        +send(NotificationMessage) DeliveryStatus
    }
    class NotificationChannel {
        <<interface>>
        +send(NotificationMessage) bool
    }
    class RetryChannelDecorator {
        -NotificationChannel _wrapped
        +send(NotificationMessage) bool
    }
    NotificationChannel <|.. EmailChannel
    NotificationChannel <|.. SMSChannel
    NotificationChannel <|.. PushChannel
    NotificationChannel <|.. RetryChannelDecorator : wraps
    NotificationService --> NotificationChannel : dispatches
```

## 2. Runnable Code Layout (`24.notification-system/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/channels.py`](src/channels.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_notification.py`](src/test_notification.py)
