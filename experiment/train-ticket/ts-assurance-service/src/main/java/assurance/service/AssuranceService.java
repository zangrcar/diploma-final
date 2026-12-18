package assurance.service;

import assurance.entity.Assurance;
import assurance.entity.AssuranceTypeBean;
import assurance.entity.PlainAssurance;
import edu.fudan.common.util.Response;
import org.springframework.http.HttpHeaders;

import java.util.List;
import java.util.UUID;

/**
 * @author fdse
 */
public interface AssuranceService {

    /**
     * find assurance by id
     *
     * @param id id
     * @param headers headers
     * @return Response
     */
    Response<Assurance> findAssuranceById(UUID id, HttpHeaders headers);

    /**
     * find assurance by order id
     *
     * @param orderId order id
     * @param headers headers
     * @return Response
     */
    Response<Assurance> findAssuranceByOrderId(UUID orderId, HttpHeaders headers);

    /**
     * find assurance by type index, order id
     *
     * @param typeIndex type index
     * @param orderId order id
     * @param headers headers
     * @return Response
     */
    Response<Assurance> create(int typeIndex,String orderId , HttpHeaders headers);

    /**
     * delete by order id
     *
     * @param assuranceId assurance id
     * @param headers headers
     * @return Response
     */
    Response<UUID> deleteById(UUID assuranceId, HttpHeaders headers);

    /**
     * delete by order id
     *
     * @param orderId order id
     * @param headers headers
     * @return Response
     */
    Response<UUID> deleteByOrderId(UUID orderId, HttpHeaders headers);

    /**
     * modify by assurance id, order id, type index
     *
     * @param assuranceId assurace id
     * @param orderId order id
     * @param typeIndex type index
     * @param headers headers
     * @return Response
     */
    Response<Assurance> modify(String assuranceId, String orderId, int typeIndex , HttpHeaders headers);

    /**
     * get all assurances
     *
     * @param headers headers
     * @return Response
     */
    Response<List<PlainAssurance>> getAllAssurances(HttpHeaders headers);

    /**
     * get all assurance types
     *
     * @param headers headers
     * @return Response
     */
    Response<List<AssuranceTypeBean>> getAllAssuranceTypes(HttpHeaders headers);
}
