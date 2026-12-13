# todo-sql backend image. Build with the context apps/todo-sql:  docker build -f deploy/Dockerfile -t todo-sql-api .   (run in apps/todo-sql)
# No secret is baked in: APP_SECRET_KEY, CORS_ORIGINS and the backup credentials come from the environment at run time.
FROM python:3.12-slim

ARG LITESTREAM_VERSION=0.3.13
ADD https://github.com/benbjohnson/litestream/releases/download/v${LITESTREAM_VERSION}/litestream-v${LITESTREAM_VERSION}-linux-amd64.tar.gz /tmp/litestream.tar.gz
RUN tar -C /usr/local/bin -xzf /tmp/litestream.tar.gz && rm /tmp/litestream.tar.gz

WORKDIR /srv
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app ./app
COPY --chmod=755 deploy/entrypoint.sh /usr/local/bin/entrypoint.sh
COPY deploy/litestream.yml /etc/litestream.yml

RUN useradd --system --uid 10001 --home-dir /srv app && mkdir /data && chown app /data
ENV APP_ENV=production \
    DATABASE_PATH=/data/todos.db \
    PORT=8080
VOLUME /data
EXPOSE 8080

# starts as root only to fix the owner of a freshly mounted volume, then drops to the unprivileged user
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
