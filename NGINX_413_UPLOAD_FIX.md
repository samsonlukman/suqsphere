# Fix `413 Request Entity Too Large` for reel uploads (Nginx)

If your mobile app uploads to `https://suqsphere.com/api/reels/` and you see:

- `413 Request Entity Too Large`
- `nginx/1.24.0 (Ubuntu)`

then **Nginx is rejecting the request body** before it reaches Django.

## 1) Update Nginx upload limit

Edit your site config (example):

- `/etc/nginx/sites-available/suqsphere`

Add or increase this inside the **`server { ... }`** block (recommended), or inside the specific **`location`** that proxies `/api/`:

```nginx
server {
    # ...existing config...

    client_max_body_size 200M;
}
```

If you want this only for API uploads:

```nginx
location /api/ {
    client_max_body_size 200M;
    proxy_pass http://127.0.0.1:8000;
    # ...other proxy_* settings...
}
```

Then validate and reload:

```bash
sudo nginx -t
sudo systemctl reload nginx
```

## 2) (Optional) Ensure Django also allows large uploads

In Django `settings.py`, you can raise limits (bytes):

```python
DATA_UPLOAD_MAX_MEMORY_SIZE = 200 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 200 * 1024 * 1024
```

Restart your app server after changing settings (Gunicorn/Uvicorn/etc).

## 3) Verify

- Retry an upload after the Nginx reload.
- Check Nginx error log if it still fails:

```bash
sudo tail -n 200 /var/log/nginx/error.log
```



