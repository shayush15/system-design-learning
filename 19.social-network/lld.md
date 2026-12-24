# Social Network — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class SocialNetworkService {
        -dict~str, User~ _users
        -dict~str, Post~ _posts
        +follow(follower_id, followee_id)
        +create_post(author_id, content, PostVisibility) Post
        +like_post(user_id, post_id)
        +get_news_feed(user_id, limit) list~Post~
    }
    class User {
        +str user_id
        +set~str~ following
        +set~str~ blocked
    }
    class Post {
        +str post_id
        +PostVisibility visibility
        +set~str~ likes
    }
    SocialNetworkService o-- User
    SocialNetworkService o-- Post
```

## 2. Runnable Code Layout (`19.social-network/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_social_network.py`](src/test_social_network.py)
