FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
WORKDIR /home/omarchy/project
RUN chown omarchy:omarchy .
COPY --chown=omarchy:omarchy repo/ ./
ENTRYPOINT []
CMD ["sleep", "infinity"]
