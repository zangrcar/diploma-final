package other.service;

import edu.fudan.common.util.Response;
import org.springframework.http.HttpHeaders;
import other.entity.*;

import java.util.ArrayList;
import java.util.List;
import java.util.Date;
import java.util.UUID;

/**
 * @author fdse
 */
public interface OrderOtherService {

    Response<Order> findOrderById(UUID id, HttpHeaders headers);

    Response<Order> create(Order newOrder, HttpHeaders headers);

    Response<Order> updateOrder(Order order, HttpHeaders headers);

    Response<Order> saveChanges(Order order, HttpHeaders headers);

    Response<Order> cancelOrder(UUID accountId, UUID orderId, HttpHeaders headers);

    Response<Order> addNewOrder(Order order, HttpHeaders headers);

    Response<UUID> deleteOrder(String orderId, HttpHeaders headers);

    Response<Order> getOrderById(String orderId, HttpHeaders headers);

    Response<Order> payOrder(String orderId, HttpHeaders headers);

    Response<String> getOrderPrice(String orderId, HttpHeaders headers);

    Response<Order> modifyOrder(String orderId, int status, HttpHeaders headers);

    Response<List<Order>> getAllOrders(HttpHeaders headers);

    Response<LeftTicketInfo> getSoldTickets(Seat seatRequest, HttpHeaders headers);

    Response<List<Order>> queryOrders(QueryInfo qi, String accountId, HttpHeaders headers);

    Response<List<Order>> queryOrdersForRefresh(QueryInfo qi, String accountId, HttpHeaders headers);

    Response alterOrder(OrderAlterInfo oai, HttpHeaders headers);

    Response<SoldTicket> queryAlreadySoldOrders(Date travelDate, String trainNumber, HttpHeaders headers);

    Response<OrderSecurity> checkSecurityAboutOrder(Date checkDate, String accountId, HttpHeaders headers);

    void initOrder(Order order, HttpHeaders headers);
}
