FROM --platform=$BUILDPLATFORM python:3.15.2-alpine3.25@sha256:1142f8d998f17781f98d18136dfa8f0793e30694ef1d495f3b64490b0efc570c

USER root

ARG USER_NAME=smdumme
ARG USER_UID=1001

COPY sm-dummy /app/
COPY requirements.txt /app/requirements.txt

WORKDIR /app/

RUN apk update && \
    apk upgrade && \
    apk add bash && \
    pip install --upgrade pip==24.* --no-cache-dir && \
    pip install -r requirements.txt --no-cache-dir && \
    adduser -D -u "${USER_UID}" "${USER_NAME}"

USER ${USER_UID}

CMD ["python", "sm-dummy"]
