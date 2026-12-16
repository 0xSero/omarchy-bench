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
ENTRYPOINT []
CMD ["/bin/bash"]
