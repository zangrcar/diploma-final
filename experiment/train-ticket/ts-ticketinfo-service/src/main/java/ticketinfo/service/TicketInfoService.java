package ticketinfo.service;

import edu.fudan.common.util.Response;
import org.springframework.http.HttpHeaders;
import ticketinfo.entity.Travel;
import ticketinfo.entity.TravelResult;

/**
 * Created by Chenjie Xu on 2017/6/6.
 */
public interface TicketInfoService {
    Response<TravelResult> queryForTravel(Travel info, HttpHeaders headers);
    Response<String> queryForStationId(String name,HttpHeaders headers);
}
