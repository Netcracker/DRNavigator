# Build context is the repository root, so that the sm-client sources of the same commit are included.
# Dockerfile.dockerignore next to this file limits the context to what the image needs.
FROM ghcr.io/netcracker/qubership-docker-integration-tests:0.6.5

ENV ROBOT_OUTPUT=${ROBOT_HOME}/output \
    SERVICE_CHECKER_SCRIPT=${ROBOT_HOME}/sm_service_checker.py \
    SERVICE_CHECKER_SCRIPT_TIMEOUT=120 \
    SM_CLIENT_HOME=/opt/sm-client \
    PYTHONDONTWRITEBYTECODE=1

# Use only the pinned Alpine release repositories (the base image also adds edge/testing)
RUN echo "https://dl-cdn.alpinelinux.org/alpine/v3.24/main" > /etc/apk/repositories \
    && echo "https://dl-cdn.alpinelinux.org/alpine/v3.24/community" >> /etc/apk/repositories \
    && apk upgrade --no-cache --available \
    && rm -rf /var/cache/apk/*

# sm-client from the same commit. Run it from SM_CLIENT_HOME: it reads ./version
COPY requirements-sc.txt ${SM_CLIENT_HOME}/requirements.txt
RUN pip3 install --no-cache-dir -r ${SM_CLIENT_HOME}/requirements.txt
COPY smclient.py version sm-client ${SM_CLIENT_HOME}/
COPY sm_client/ ${SM_CLIENT_HOME}/sm_client/

COPY integration-tests/docker/sm_service_checker.py ${ROBOT_HOME}/sm_service_checker.py
COPY integration-tests/docker/run_tests.sh /run_tests.sh
COPY integration-tests/robot ${ROBOT_HOME}

RUN mkdir -p ${ROBOT_OUTPUT} \
    && chmod +x /run_tests.sh ${SM_CLIENT_HOME}/sm-client \
    && chown -R 1000:0 ${ROBOT_HOME} \
    && chmod -R 775 ${ROBOT_HOME}

USER 1000:0

ENTRYPOINT ["/run_tests.sh"]
