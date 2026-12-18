package travel.service;

import edu.fudan.common.util.Response;
import org.springframework.http.HttpHeaders;
import travel.entity.*;

import java.util.ArrayList;
import java.util.List;

/**
 * @author  Chenjie Xu
 * @date 2017/5/9.
 */
public interface TravelService {

    Response<Void> create(TravelInfo info, HttpHeaders headers);

    Response<Trip> retrieve(String tripId, HttpHeaders headers);

    Response<Trip> update(TravelInfo info, HttpHeaders headers);

    Response<String> delete(String tripId, HttpHeaders headers);

    Response<List<TripResponse>> query(TripInfo info, HttpHeaders headers);

    Response<TripAllDetail> getTripAllDetailInfo(TripAllDetailInfo gtdi, HttpHeaders headers);

    Response<Route> getRouteByTripId(String tripId, HttpHeaders headers);

    Response<TrainType> getTrainTypeByTripId(String tripId, HttpHeaders headers);

    Response<List<Trip>> queryAll(HttpHeaders headers);

    Response<ArrayList<ArrayList<Trip>>>  getTripByRoute(ArrayList<String> routeIds, HttpHeaders headers);

    Response<List<AdminTrip>> adminQueryAll(HttpHeaders headers);
}
