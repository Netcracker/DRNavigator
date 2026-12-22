FROM --platform=$BUILDPLATFORM debian:bookworm-slim@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c

RUN apt update && apt install -y netcat-openbsd iproute2 curl unzip && \
    curl -OL https://github.com/Netcracker/KubeMarine/releases/latest/download/package.zip && \
    unzip package.zip "dist/kubemarine-*.tar.gz" && \
    tar --wildcards -xv -f dist/kubemarine-*.tar.gz -C dist '*/ipip_check.gz'  && \
    find dist -name 'ipip_check.gz' -exec mv {} /bin \; && \
    gzip -d /bin/ipip_check.gz && \
    rm  package.zip && rm -R dist && \
    apt clean autoclean
