FROM omarchy-sandbox:4.6
USER root
WORKDIR /home/omarchy/omarchy-power
COPY --chown=omarchy:omarchy omarchy-power/ ./
RUN chown omarchy:omarchy .
ENV HOME=/home/omarchy
ENTRYPOINT []
CMD ["/bin/bash"]
