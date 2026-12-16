FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
CMD ["sleep","infinity"]
ENV HOME=/home/omarchy PYTHONDONTWRITEBYTECODE=1
RUN pacman -Rdd --noconfirm uwsm
ADD meson.tar.gz /opt/meson/
COPY ninja /usr/local/bin/ninja
RUN ln -s /opt/meson/meson.py /usr/local/bin/meson
WORKDIR /home/omarchy/uwsm
COPY --chown=omarchy:omarchy uwsm/ ./
RUN chown omarchy:omarchy . && runuser -u omarchy -- meson setup /tmp/smoke-build -Dman-pages=disabled -Duuctl=enabled --prefix=/tmp/smoke-install && runuser -u omarchy -- meson install -C /tmp/smoke-build && rm -rf /tmp/smoke-build /tmp/smoke-install
