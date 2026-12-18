package travel.entity;

import lombok.Data;

/**
 * @author fdse
 */
@Data
public class TripAllDetail {
    @io.swagger.v3.oas.annotations.media.Schema(nullable = true, description = "null when the trip does not exist or the travel date is before today")
    private TripResponse tripResponse;

    @io.swagger.v3.oas.annotations.media.Schema(nullable = true, description = "null when the trip does not exist or has no seat information")
    private Trip trip;

    public TripAllDetail() {
    }

    public TripAllDetail(TripResponse tripResponse, Trip trip) {
        this.tripResponse = tripResponse;
        this.trip = trip;
    }

}
