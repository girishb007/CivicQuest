FROM softwaremill/elasticmq-native:1.6.15
USER 0
RUN apk upgrade --no-cache
COPY infrastructure/docker/elasticmq.conf /opt/elasticmq.conf
USER 1001:0
