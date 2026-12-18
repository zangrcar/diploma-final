package travel.entity;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

import java.util.ArrayList;

/** Concrete OpenAPI view of the historical bare-list train-search validation branch. */
@JsonIgnoreProperties({"empty"})
public class TripResponseList extends ArrayList<TripResponse> {
}
