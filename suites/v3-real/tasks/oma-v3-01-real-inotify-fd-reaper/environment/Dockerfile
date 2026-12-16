FROM omarchy-sandbox:4.6
USER root
WORKDIR /home/omarchy/theme-supervisor
COPY --chown=omarchy:omarchy theme-supervisor/ ./
RUN chown omarchy:omarchy .
ENV HOME=/home/omarchy
ENTRYPOINT []
CMD ["/bin/bash"]
