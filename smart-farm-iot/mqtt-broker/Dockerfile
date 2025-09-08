FROM eclipse-mosquitto:2.0.18

# Create necessary directories
RUN mkdir -p /mosquitto/data /mosquitto/log /mosquitto/config

# Copy configuration file
COPY mosquitto.conf /mosquitto/config/mosquitto.conf

# Set proper permissions
RUN chown -R mosquitto:mosquitto /mosquitto/data /mosquitto/log
RUN chmod -R 755 /mosquitto/data /mosquitto/log

# Expose ports
EXPOSE 1883 9001

# Use the custom configuration
CMD ["/usr/sbin/mosquitto", "-c", "/mosquitto/config/mosquitto.conf"]