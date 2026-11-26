from .main import RabbitMQMessagingConfig,ExchangeType
from .controllers.service_controller import service_main_controller
from .msgqueue_consumers.shopconfig_msgqueue_consumer import ShopConfigMsgQueueConsumer
import asyncio
from icecream import ic

async def worker():
    while True:
        rabbitmq_conn = None
        try:
            rabbitmq_conn=await RabbitMQMessagingConfig.get_rabbitmq_connection()
            rabbitmq_msg_obj=RabbitMQMessagingConfig(rabbitMQ_connection=rabbitmq_conn)

            # Exchanges
            exchanges=[
                {'name':'customers.service.exchange','exc_type':ExchangeType.DIRECT},
            ]

            for exchange in exchanges:
                await rabbitmq_msg_obj.create_exchange(name=exchange['name'],exchange_type=exchange['exc_type'])

            # Queues
            queues=[
                {'exc_name':'customers.service.exchange','q_name':'customers.service.queue','r_key':'customers.service.routing.key'}
            ]

            for queue in queues:
                queue=await rabbitmq_msg_obj.create_queue(
                    exchange_name=queue['exc_name'],
                    queue_name=queue['q_name'],
                    routing_key=queue['r_key']
                )

            # Consumers
            consumers=[
                {'q_name':'customers.service.queue','handler':service_main_controller}
            ]

            for consumer in consumers:
                await rabbitmq_msg_obj.consume_event(queue_name=consumer['q_name'],handler=consumer['handler'])

            ic("Customer Service RabbitMQ Worker running.")
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            break
        except Exception as e:
            ic("Customer Service RabbitMQ Worker error, retrying in 5 seconds:", e)
            await asyncio.sleep(5)
        finally:
            if rabbitmq_conn and not rabbitmq_conn.is_closed:
                try:
                    await rabbitmq_conn.close()
                except Exception:
                    pass
