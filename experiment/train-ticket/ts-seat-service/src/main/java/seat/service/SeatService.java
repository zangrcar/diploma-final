package seat.service;

import edu.fudan.common.util.Response;
import org.springframework.http.HttpHeaders;
import seat.entity.Seat;
import seat.entity.Ticket;

/**
 * @author fdse
 */
public interface SeatService {

    Response<Ticket> distributeSeat(Seat seatRequest, HttpHeaders headers);
    Response<Integer> getLeftTicketOfInterval(Seat seatRequest, HttpHeaders headers);
}
