FROM nodered/node-red:5.0.7
USER root
RUN apk add --no-cache su-exec
ENV NODE_PATH=/usr/src/node-red/node_modules
COPY entrypoint.sh /opt/lab/entrypoint.sh
COPY settings.js flows.json /opt/lab/
RUN chmod 755 /opt/lab/entrypoint.sh
ENTRYPOINT ["/opt/lab/entrypoint.sh"]
CMD ["npm", "start", "--", "--userDir", "/data", "--settings", "/opt/lab/settings.js"]
