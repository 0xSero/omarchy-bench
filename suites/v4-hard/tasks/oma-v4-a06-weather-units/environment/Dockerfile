FROM node@sha256:14078204b6bb268c107ceff6d3c43f45a888105e5c2b18b14c32b3409d93a1b0 AS node_runtime
FROM omarchy-sandbox:4.6
USER root
WORKDIR /home/omarchy/checkout
RUN chown omarchy:omarchy . && rm -rf /usr/share/omarchy && ln -s /home/omarchy/checkout /usr/share/omarchy
COPY checkout.tar.gz /tmp/checkout.tar.gz
USER omarchy
RUN tar --no-same-owner -xzf /tmp/checkout.tar.gz
USER root
RUN rm /tmp/checkout.tar.gz
ENV HOME=/home/omarchy OMARCHY_PATH=/home/omarchy/checkout
COPY --from=node_runtime /usr/local/bin/node /usr/local/bin/node
ENTRYPOINT []
CMD ["/bin/bash"]
