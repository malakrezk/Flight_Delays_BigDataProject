# Member 2: Apache Spark 3.5.3 with Python 3.8.
# Spark 3.5.3 includes the Hadoop 3.3.4 client, which works with HDFS 3.3.6.
FROM apache/spark:3.5.3-python3

USER root

# Spark MLlib (pyspark.ml) needs numpy. 1.24.4 is the last version for Python 3.8.
RUN pip3 install --no-cache-dir numpy==1.24.4

# Make spark-submit and pyspark available as commands.
ENV PATH="/opt/spark/bin:${PATH}"

# Defaults for every spark-submit: 3 GB driver memory and only warnings in the log.
RUN mkdir -p /opt/spark/conf \
 && echo "spark.driver.memory 3g" > /opt/spark/conf/spark-defaults.conf \
 && printf '%s\n' \
    'rootLogger.level = warn' \
    'rootLogger.appenderRef.stdout.ref = console' \
    'appender.console.type = Console' \
    'appender.console.name = console' \
    'appender.console.target = SYSTEM_ERR' \
    'appender.console.layout.type = PatternLayout' \
    'appender.console.layout.pattern = %d{HH:mm:ss} %p %c{1}: %m%n' \
    'logger.native.name = org.apache.hadoop.util.NativeCodeLoader' \
    'logger.native.level = error' \
    > /opt/spark/conf/log4j2.properties
