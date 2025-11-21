@echo off
echo ========================================================
echo    KAFKA INSTALLATION FOR TRADING SYSTEM
echo ========================================================
echo.
echo This script will download and install Apache Kafka, which is required
echo for the trading system to function properly.
echo.
echo Press any key to continue or CTRL+C to cancel...
pause > nul

REM Create directories
if not exist "kafka" mkdir kafka
cd kafka

REM Download Kafka
echo Downloading Apache Kafka...
powershell -Command "Invoke-WebRequest -Uri 'https://downloads.apache.org/kafka/3.6.1/kafka_2.13-3.6.1.tgz' -OutFile 'kafka.tgz'"

REM Extract Kafka
echo Extracting Kafka...
powershell -Command "tar -xzf kafka.tgz"

REM Rename directory
echo Setting up Kafka...
move kafka_2.13-3.6.1 kafka

REM Create start scripts
echo Creating start scripts...

REM Create Zookeeper start script
echo @echo off > start_zookeeper.bat
echo echo Starting Zookeeper... >> start_zookeeper.bat
echo cd kafka >> start_zookeeper.bat
echo bin\windows\zookeeper-server-start.bat config\zookeeper.properties >> start_zookeeper.bat

REM Create Kafka start script
echo @echo off > start_kafka.bat
echo echo Starting Kafka... >> start_kafka.bat
echo cd kafka >> start_kafka.bat
echo bin\windows\kafka-server-start.bat config\server.properties >> start_kafka.bat

REM Create topic creation script
echo @echo off > create_topics.bat
echo echo Creating Kafka topics for trading system... >> create_topics.bat
echo cd kafka >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic market_data --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic market_data.ticker --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic market_data.orderbook --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic market_data.trades --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic feature_data --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic model_predict --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic model_predict_result --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic model_metrics --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic model_control --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic model_monitoring --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic model_service --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic trading_signals --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic strategy_control --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic risk_alerts --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic execution_orders --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic execution_status --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic system_metrics --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic portfolio_updates --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic trade_requests --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic trade_responses --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo bin\windows\kafka-topics.bat --create --topic system_control --bootstrap-server localhost:9092 --partitions 3 --replication-factor 1 >> create_topics.bat
echo echo All topics created successfully! >> create_topics.bat
echo pause >> create_topics.bat

cd ..

echo.
echo ========================================================
echo    KAFKA INSTALLATION COMPLETE
echo ========================================================
echo.
echo To start Kafka:
echo 1. First run start_zookeeper.bat
echo 2. Then run start_kafka.bat in a new command prompt
echo 3. Finally run create_topics.bat to create the required topics
echo.
echo After Kafka is running, you can start the trading system with:
echo start_trading_system_fixed.bat
echo.
echo Press any key to exit...
pause > nul
