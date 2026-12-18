# Meta setup (one-time, by hand)

Meta renames products and permissions often. Treat names below as what to look for, and confirm in Meta's current
Instagram Platform docs ("Content publishing").

1. **Instagram professional account** (Business or Creator).
2. **Meta business portfolio** (business.facebook.com) that owns the Instagram account. A fresh portfolio worked
   better than an older restricted one; if a portfolio is flagged or restricted, API access fails in confusing ways.
3. **Meta app** (developers.facebook.com), business type, with the Instagram API product added and the Instagram
   account connected.
4. **Token.** Two options:
   - *System user* in the business portfolio (recommended for automation): create a system user, assign it the
     Instagram account and the app as assets, generate a token with the content-publishing, basic and
     insights permissions (`instagram_content_publish`, `instagram_basic`, `instagram_manage_insights` at the time
     of writing). System-user tokens can be set to never expire, so the automation does not die after 60 days.
   - *User or Page token* via Facebook Login: works too, but expires; you need a refresh routine.
5. **Account id.** `tools/ig.py` finds it from the handle (`me/assigned_instagram_accounts` for system users,
   `me/accounts` → `instagram_business_account` for page tokens) and caches it in `secrets/ig_user_id.txt`.
6. **Check**: `python3 tools/ig.py check` prints the token owner, the account, follower count and recent posts.

Keep `secrets/` out of git (`.gitignore`), out of logs, and out of chats with assistants. To put a token in place
without it passing through a chat: copy it in the browser, then `pbpaste > secrets/instagram_token.txt`.
