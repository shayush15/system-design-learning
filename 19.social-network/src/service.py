import threading
from enums import PostVisibility
from models import Comment, Post, User


class SocialNetworkService:
    def __init__(self):
        self._lock = threading.Lock()
        self._users: dict[str, User] = {}
        self._posts: dict[str, Post] = {}
        self._user_posts: dict[str, list[str]] = {}

    def register_user(self, name: str) -> User:
        u = User(name=name)
        with self._lock:
            self._users[u.user_id] = u
            self._user_posts[u.user_id] = []
        return u

    def follow(self, follower_id: str, followee_id: str) -> None:
        if follower_id == followee_id:
            raise ValueError("Cannot follow yourself")
        with self._lock:
            f1 = self._users[follower_id]
            f2 = self._users[followee_id]
            if follower_id in f2.blocked:
                raise PermissionError("User is blocked")
            f1.following.add(followee_id)
            f2.followers.add(follower_id)

    def block_user(self, user_id: str, target_id: str) -> None:
        with self._lock:
            u = self._users[user_id]
            target = self._users[target_id]
            u.blocked.add(target_id)
            u.followers.discard(target_id)
            target.following.discard(user_id)

    def create_post(
        self,
        author_id: str,
        content: str,
        visibility: PostVisibility = PostVisibility.PUBLIC,
    ) -> Post:
        if not content.strip():
            raise ValueError("Post content cannot be empty")
        with self._lock:
            if author_id not in self._users:
                raise ValueError("Unknown author")
            post = Post(author_id=author_id, content=content.strip(), visibility=visibility)
            self._posts[post.post_id] = post
            self._user_posts[author_id].append(post.post_id)
            return post

    def like_post(self, user_id: str, post_id: str) -> int:
        with self._lock:
            post = self._posts[post_id]
            if user_id in post.likes:
                post.likes.remove(user_id)
            else:
                post.likes.add(user_id)
            return len(post.likes)

    def add_comment(self, user_id: str, post_id: str, text: str) -> Comment:
        with self._lock:
            post = self._posts[post_id]
            c = Comment(author_id=user_id, text=text)
            post.comments.append(c)
            return c

    def get_news_feed(self, user_id: str, limit: int = 20) -> list[Post]:
        with self._lock:
            viewer = self._users[user_id]
            sources = set(viewer.following) | {user_id}
            feed: list[Post] = []
            for author_id in sources:
                author = self._users[author_id]
                if user_id in author.blocked or author_id in viewer.blocked:
                    continue
                for pid in self._user_posts.get(author_id, []):
                    post = self._posts[pid]
                    if post.visibility == PostVisibility.FOLLOWERS_ONLY and author_id != user_id and user_id not in author.followers:
                        continue
                    feed.append(post)
            feed.sort(key=lambda p: p.created_at, reverse=True)
            return feed[:limit]
