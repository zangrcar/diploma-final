package ticketinfo.service;

import edu.fudan.common.util.Response;
import org.junit.Assert;
import org.junit.Before;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.junit.runners.JUnit4;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.Mockito;
import org.mockito.MockitoAnnotations;
import org.springframework.http.*;
import org.springframework.web.client.RestTemplate;
import ticketinfo.entity.Travel;

@RunWith(JUnit4.class)
public class TicketInfoServiceImplTest {

    @InjectMocks
    private TicketInfoServiceImpl ticketInfoServiceImpl;

    @Mock
    private RestTemplate restTemplate;

    private HttpHeaders headers = new HttpHeaders();

    @Before
    public void setUp() {
        MockitoAnnotations.initMocks(this);
    }

    @Test
    public void testQueryForTravel() {
        Travel info = new Travel();
        HttpEntity requestEntity = new HttpEntity(info, headers);
        Response<ticketinfo.entity.TravelResult> response = new Response<>();
        ResponseEntity<Response<ticketinfo.entity.TravelResult>> re = new ResponseEntity<>(response, HttpStatus.OK);
        //baseline v2: queryForTravel() uses exchange(..., ParameterizedTypeReference) since the technical layer
        Mockito.when(restTemplate.exchange(
                Mockito.eq("http://ts-basic-service:15680/api/v1/basicservice/basic/travel"),
                Mockito.eq(HttpMethod.POST),
                Mockito.eq(requestEntity),
                Mockito.<org.springframework.core.ParameterizedTypeReference<Response<ticketinfo.entity.TravelResult>>>any())).thenReturn(re);
        Response result = ticketInfoServiceImpl.queryForTravel(info, headers);
        Assert.assertEquals(new Response<>(null, null, null), result);
    }

    @Test
    public void testQueryForStationId() {
        HttpEntity requestEntity = new HttpEntity(headers);
        Response<String> response = new Response<>();
        ResponseEntity<Response<String>> re = new ResponseEntity<>(response, HttpStatus.OK);
        //baseline v2: queryForStationId() uses exchange(..., ParameterizedTypeReference) since the technical layer
        Mockito.when( restTemplate.exchange(
                Mockito.eq("http://ts-basic-service:15680/api/v1/basicservice/basic/name"),
                Mockito.eq(HttpMethod.GET),
                Mockito.eq(requestEntity),
                Mockito.<org.springframework.core.ParameterizedTypeReference<Response<String>>>any())).thenReturn(re);
        Response result = ticketInfoServiceImpl.queryForStationId("name", headers);
        Assert.assertEquals(new Response<>(null, null, null), result);
    }

}
