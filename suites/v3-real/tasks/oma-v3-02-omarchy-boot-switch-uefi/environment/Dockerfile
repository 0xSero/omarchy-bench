FROM omarchy-sandbox:4.6
USER root
WORKDIR /home/omarchy/omarchy-boot-repo
COPY --chown=omarchy:omarchy omarchy-boot-repo/ ./
RUN chown omarchy:omarchy .
ENV HOME=/home/omarchy
ENTRYPOINT []
CMD ["/bin/bash"]
