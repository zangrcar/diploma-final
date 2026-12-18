package order.controller;

import com.netflix.hystrix.contrib.javanica.annotation.HystrixCommand;
import com.netflix.hystrix.contrib.javanica.annotation.HystrixProperty;
import edu.fudan.common.util.Response;
import order.entity.*;
import order.service.OrderService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpEntity;
import org.springframework.http.ResponseEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.web.bind.annotation.*;

import java.util.Date;

import static org.springframework.http.ResponseEntity.ok;

/**
 * @author fdse
 */
@RestController
@RequestMapping("/api/v1/orderservice")
public class OrderController {

    @Autowired
    private OrderService orderService;

    private static final Logger LOGGER = LoggerFactory.getLogger(OrderController.class);

    @GetMapping(path = "/welcome")
    public String home() {
        return "Welcome to [ Order Service ] !";
    }

    /***************************For Normal Use***************************/

    @PostMapping(value = "/order/tickets")
    public ResponseEntity<Response<LeftTicketInfo>> getTicketListByDateAndTripId(@RequestBody Seat seatRequest, @RequestHeader HttpHeaders headers) {
        OrderController.LOGGER.info("[Order Service][Get Sold Ticket] Date: {}", seatRequest.getTravelDate().toString());
        return ok(orderService.getSoldTickets(seatRequest, headers));
    }

    @CrossOrigin(origins = "*")
    @PostMapping(path = "/order")
    public ResponseEntity<Response<Order>> createNewOrder(@RequestBody Order createOrder, @RequestHeader HttpHeaders headers) {
        OrderController.LOGGER.info("[Order Service][Create Order] Create Order form {} ---> {} at {}", createOrder.getFrom(), createOrder.getTo(), createOrder.getTravelDate());
        OrderController.LOGGER.info("[Order Service][Verify Login] Success");
        return ok(orderService.create(createOrder, headers));
    }

    @CrossOrigin(origins = "*")
    @PostMapping(path = "/order/admin")
    public ResponseEntity<Response<Order>> addcreateNewOrder(@RequestBody Order order, @RequestHeader HttpHeaders headers) {
        return ok(orderService.addNewOrder(order, headers));
    }

    @CrossOrigin(origins = "*")
    @PostMapping(path = "/order/query")
    @edu.fudan.common.openapi.DocumentedValidationErrorResponse
    public ResponseEntity<Response<java.util.List<Order>>> queryOrders(@javax.validation.Valid @RequestBody OrderInfo qi,
                                  @RequestHeader HttpHeaders headers) {
        OrderController.LOGGER.info("[Order Other Service][Query Orders] Query Orders for {}", qi.getLoginId());
        OrderController.LOGGER.info("[Order Other Service][Verify Login] Success");
        return ok(orderService.queryOrders(qi, qi.getLoginId(), headers));
    }

    @CrossOrigin(origins = "*")
    @PostMapping(path = "/order/refresh")
    @HystrixCommand(fallbackMethod = "queryOrdersForRefreshFallback", commandProperties = {
            @HystrixProperty(name = "execution.isolation.thread.timeoutInMilliseconds", value = "5000")
    })
    @edu.fudan.common.openapi.DocumentedValidationErrorResponse
    public ResponseEntity<Response<java.util.List<Order>>> queryOrdersForRefresh(@javax.validation.Valid @RequestBody OrderInfo qi,
                                            @RequestHeader HttpHeaders headers) {
        OrderController.LOGGER.info("[Order Other Service][Query Orders] Query Orders for {}", qi.getLoginId());
        return ok(orderService.queryOrdersForRefresh(qi, qi.getLoginId(), headers));
    }

    @CrossOrigin(origins = "*")
    @GetMapping(path = "/order/{travelDate}/{trainNumber}")
    public ResponseEntity<Response<SoldTicket>> calculateSoldTicket(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "java.util.Date bound from the path with Date#parse syntax, e.g. 'Wed Jan 15 00:00:00 GMT 2030'; epoch milliseconds are rejected.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string")) Date travelDate, @PathVariable String trainNumber,
                                          @RequestHeader HttpHeaders headers) {
        OrderController.LOGGER.info("[Order Other Service][Calculate Sold Tickets] Date: {} TrainNumber: {}", travelDate, trainNumber);
        return ok(orderService.queryAlreadySoldOrders(travelDate, trainNumber, headers));
    }

    @CrossOrigin(origins = "*")
    @GetMapping(path = "/order/price/{orderId}")
    public ResponseEntity<Response<String>> getOrderPrice(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String orderId, @RequestHeader HttpHeaders headers) {
        OrderController.LOGGER.info("[Order Other Service][Get Order Price] Order Id: {}", orderId);
        // String
        return ok(orderService.getOrderPrice(orderId, headers));
    }


    @CrossOrigin(origins = "*")
    @GetMapping(path = "/order/orderPay/{orderId}")
    public ResponseEntity<Response<Order>> payOrder(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String orderId, @RequestHeader HttpHeaders headers) {
        OrderController.LOGGER.info("[Order Other Service][Pay Order] Order Id: {}", orderId);
        // Order
        return ok(orderService.payOrder(orderId, headers));
    }

    @CrossOrigin(origins = "*")
    @GetMapping(path = "/order/{orderId}")
    public ResponseEntity<Response<Order>> getOrderById(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String orderId, @RequestHeader HttpHeaders headers) {
        OrderController.LOGGER.info("[Order Other Service][Get Order By Id] Order Id: {}", orderId);
        // Order
        return ok(orderService.getOrderById(orderId, headers));
    }

    @CrossOrigin(origins = "*")
    @GetMapping(path = "/order/status/{orderId}/{status}")
    public ResponseEntity<Response<Order>> modifyOrder(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String orderId, @PathVariable int status, @RequestHeader HttpHeaders headers) {
        OrderController.LOGGER.info("[Order Other Service][Modify Order Status] Order Id: {}", orderId);
        // Order
        return ok(orderService.modifyOrder(orderId, status, headers));
    }


    @CrossOrigin(origins = "*")
    @GetMapping(path = "/order/security/{checkDate}/{accountId}")
    public ResponseEntity<Response<OrderSecurity>> securityInfoCheck(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "java.util.Date bound from the path with Date#parse syntax, e.g. 'Wed Jan 15 00:00:00 GMT 2030'; epoch milliseconds are rejected.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string")) Date checkDate, @PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String accountId,
                                        @RequestHeader HttpHeaders headers) {
        OrderController.LOGGER.info("[Order Other Service][Security Info Get] {}", accountId);
        return ok(orderService.checkSecurityAboutOrder(checkDate, accountId, headers));
    }


    @CrossOrigin(origins = "*")
    @PutMapping(path = "/order")
    public ResponseEntity<Response<Order>> saveOrderInfo(@RequestBody Order orderInfo,
                                    @RequestHeader HttpHeaders headers) {

        OrderController.LOGGER.info("[Order Other Service][Verify Login] Success");
        return ok(orderService.saveChanges(orderInfo, headers));
    }

    @CrossOrigin(origins = "*")
    @PutMapping(path = "/order/admin")
    public ResponseEntity<Response<Order>> updateOrder(@RequestBody Order order, @RequestHeader HttpHeaders headers) {
        // Order
        return ok(orderService.updateOrder(order, headers));
    }


    @CrossOrigin(origins = "*")
    @DeleteMapping(path = "/order/{orderId}")
    public ResponseEntity<Response<Order>> deleteOrder(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String orderId, @RequestHeader HttpHeaders headers) {
        OrderController.LOGGER.info("[Order Other Service][Delete Order] Order Id: {}", orderId);
        // Order
        return ok(orderService.deleteOrder(orderId, headers));
    }

    /***************For super admin(Single Service Test*******************/

    @CrossOrigin(origins = "*")
    @GetMapping(path = "/order")
    public ResponseEntity<Response<java.util.List<Order>>> findAllOrder(@RequestHeader HttpHeaders headers) {
        OrderController.LOGGER.info("[Order Other Service][Find All Order]");
        // ArrayList<Order>
        return ok(orderService.getAllOrders(headers));
    }


    private ResponseEntity<Response<java.util.List<Order>>> queryOrdersForRefreshFallback(@RequestBody OrderInfo qi, @RequestHeader HttpHeaders headers) {
        return ResponseEntity.ok(new Response<java.util.List<Order>>());
    }
}
