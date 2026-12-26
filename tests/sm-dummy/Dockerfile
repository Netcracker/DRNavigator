FROM --platform=$BUILDPLATFORM python:3.15.3-alpine3.25@sha256:13776e2caf0d34b5e76aedb7cec8682d4912b694e2cfda15ec7391124c1d211b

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
