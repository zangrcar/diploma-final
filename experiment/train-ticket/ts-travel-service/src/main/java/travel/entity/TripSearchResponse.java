package travel.entity;

import edu.fudan.common.util.Response;

import java.util.List;

/** Concrete OpenAPI view of the normal train-search response envelope. */
public class TripSearchResponse extends Response<List<TripResponse>> {
}
