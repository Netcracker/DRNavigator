FROM ghcr.io/netcracker/qubership-docker-integration-tests:0.6.5

ENV ROBOT_OUTPUT=${ROBOT_HOME}/output \
    SERVICE_CHECKER_SCRIPT=${ROBOT_HOME}/sm_service_checker.py \
    SERVICE_CHECKER_SCRIPT_TIMEOUT=120 \
    PYTHONDONTWRITEBYTECODE=1

# Use only the pinned Alpine release repositories (the base image also adds edge/testing)
RUN echo "https://dl-cdn.alpinelinux.org/alpine/v3.24/main" > /etc/apk/repositories \
    && echo "https://dl-cdn.alpinelinux.org/alpine/v3.24/community" >> /etc/apk/repositories \
    && apk upgrade --no-cache --available \
    && rm -rf /var/cache/apk/*

COPY docker/sm_service_checker.py ${ROBOT_HOME}/sm_service_checker.py
COPY docker/run_tests.sh /run_tests.sh
COPY robot ${ROBOT_HOME}

RUN mkdir -p ${ROBOT_OUTPUT} \
    && chmod +x /run_tests.sh \
    && chown -R 1000:0 ${ROBOT_HOME} \
    && chmod -R 775 ${ROBOT_HOME}

USER 1000:0

ENTRYPOINT ["/run_tests.sh"]
