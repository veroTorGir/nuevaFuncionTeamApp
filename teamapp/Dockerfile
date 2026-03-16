FROM python:3.10.16

ARG USER_ID
ARG GROUP_ID

ENV HOME=/home/app

RUN export LC_ALL=es_ES.UTF-8

# Crear usuario sin privilegios
RUN addgroup --gid $GROUP_ID app
#RUN adduser --disabled-password --gecos '' app
RUN adduser --disabled-password --gecos '' --uid $USER_ID --gid $GROUP_ID app

USER app

WORKDIR ${HOME}
ENV PATH=$HOME/.local/bin:$PATH

ADD requirements.txt ${HOME}/requirements.txt
#COPY db.sqlite3 ${HOME}/db.sqlite3
#RUN chown app:app ${HOME}/db.sqlite3
RUN pip install --upgrade pip==25.3
RUN pip install -r requirements.txt

