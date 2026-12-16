FROM omarchy-sandbox:4.6
USER root
COPY node.gz /tmp/
COPY node.LICENSE /usr/local/share/licenses/node/LICENSE
RUN gzip -dc /tmp/node.gz > /usr/local/bin/node && chmod 755 /usr/local/bin/node && rm /tmp/node.gz && node --version
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
WORKDIR /home/omarchy/project
RUN chown omarchy:omarchy .
COPY --chown=omarchy:omarchy repo/ ./
ENTRYPOINT []
CMD ["sleep", "infinity"]
