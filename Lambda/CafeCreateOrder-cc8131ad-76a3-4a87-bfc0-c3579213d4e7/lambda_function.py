import json
import boto3
import uuid

from decimal import Decimal
from datetime import datetime, timezone

dynamodb = boto3.resource('dynamodb')

products_table = dynamodb.Table('CafeProducts')
orders_table = dynamodb.Table('CafeOrders')


def lambda_handler(event, context):

    try:
        # Read the incoming order
        body = event.get('body', event)

        if isinstance(body, str):
            body = json.loads(body)

        items = body.get('items', [])

        if not isinstance(items, list) or not items:
            return response(400, {
                'message': 'Order must contain at least one item.'
            })

        order_items = []
        total = Decimal('0.00')

        # Retrieve product information from DynamoDB
        for item in items:

            product_id = str(item['productId'])
            quantity = item['quantity']

            if type(quantity) is not int or quantity <= 0:
                return response(400, {
                    'message': 'Quantity must be a positive integer.'
                })

            result = products_table.get_item(
                Key={'productId': product_id}
            )

            product = result.get('Item')

            if not product:
                return response(404, {
                    'message': f'Product {product_id} not found.'
                })

            price = Decimal(str(product['price']))
            subtotal = price * quantity

            total += subtotal

            order_items.append({
                'productId': product_id,
                'productName': product['productName'],
                'quantity': quantity,
                'price': price,
                'subtotal': subtotal
            })

        # Generate a unique order ID
        order_id = str(uuid.uuid4())

        # Create the order record
        order = {
            'orderId': order_id,
            'orderDate': datetime.now(timezone.utc).isoformat(),
            'items': order_items,
            'total': total,
            'status': 'PLACED'
        }

        # Save the order to DynamoDB
        orders_table.put_item(Item=order)

        return response(201, {
            'message': 'Order created successfully.',
            'orderId': order_id,
            'total': total,
            'status': 'PLACED'
        })

    except (KeyError, ValueError, TypeError):
        return response(400, {
            'message': 'Invalid order data.'
        })

    except Exception as e:
        print(str(e))

        return response(500, {
            'message': 'Unable to create order.'
        })


def response(status_code, body):

    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json'
        },
        'body': json.dumps(body, default=float)
    }